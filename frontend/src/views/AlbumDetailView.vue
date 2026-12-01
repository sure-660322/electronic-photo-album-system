<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'

import { ApiError, api, type Album, type Photo } from '@/api/client'
import AppIcon from '@/components/AppIcon.vue'
import { useSession } from '@/stores/session'

const albumId = Number(useRoute().params.id)
const { state } = useSession()
const album = ref<Album>()
const photos = ref<Photo[]>([])
const loadError = ref('')
const photoError = ref(false)
const loading = ref(true)
const failedImages = ref(new Set<number>())
const picker = ref<HTMLInputElement>()
const pending = ref(false)
const current = ref(0)
const total = ref(0)
const uploaded = ref(0)
const uploadErrors = ref<string[]>([])
const retryItems = ref<{ file: File; id: string }[]>([])

const isOwner = computed(() => !!album.value && album.value.owner_id === state.user?.id && state.user.role === 'member')
const back = computed(() => ({ name: isOwner.value ? 'my-albums' : 'albums' }))

async function loadPhotos() {
  photoError.value = false
  try {
    const data = await api.get<{ items: Photo[] }>(`/api/albums/${albumId}/photos`)
    photos.value = data.items
  } catch {
    photoError.value = true
  }
}

async function loadAlbum() {
  loadError.value = ''
  loading.value = true
  try {
    album.value = await api.get<Album>(`/api/albums/${albumId}`)
    await loadPhotos()
  } catch (error) {
    loadError.value = error instanceof ApiError ? error.message : '相册加载失败，请重试。'
  } finally {
    loading.value = false
  }
}

async function upload(items: { file: File; id: string }[]) {
  if (pending.value || !items.length) return
  pending.value = true
  uploadErrors.value = []
  retryItems.value = []
  uploaded.value = 0
  current.value = 0
  total.value = items.length

  try {
    for (const item of items) {
      current.value++
      const data = new FormData()
      data.append('file', item.file)
      data.append('upload_id', item.id)
      try {
        const photo = await api.upload<Photo>(`/api/albums/${albumId}/photos`, data)
        if (!photos.value.some(existing => existing.id === photo.id)) photos.value.unshift(photo)
        uploaded.value++
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) break
        const reason = error instanceof ApiError ? error.message : '连接中断，请重试。'
        uploadErrors.value.push(`${item.file.name}：${reason}`)
        if (!(error instanceof ApiError) || error.status >= 500) retryItems.value.push(item)
      }
    }
  } finally {
    pending.value = false
  }
}

function selectFiles(event: Event) {
  const input = event.target as HTMLInputElement
  const items = Array.from(input.files ?? [], file => ({ file, id: crypto.randomUUID() }))
  input.value = ''
  void upload(items)
}

onMounted(loadAlbum)
</script>

<template>
  <RouterLink :to="back" class="back-link"><AppIcon name="back" />{{ isOwner ? '返回我的相册' : '返回相册列表' }}</RouterLink>

  <div v-if="loading" class="empty surface" role="status"><span class="spinner"></span>正在加载相册</div>
  <div v-else-if="loadError" class="empty surface" role="alert">
    <AppIcon name="alert" /><strong>{{ loadError }}</strong>
    <button type="button" class="btn btn-ghost" @click="loadAlbum">重新加载</button>
  </div>
  <template v-else-if="album">
    <div class="page-top detail-top">
      <div>
        <h1>{{ album.name }}</h1>
        <div class="detail-meta">
          <span><AppIcon :name="album.visibility === 'private' ? 'lock' : 'globe'" />{{ album.visibility === 'private' ? '私有' : '公开' }}</span>
          <span>{{ album.category.name }}</span>
          <span v-if="!photoError">{{ photos.length }} 张照片</span>
        </div>
      </div>
      <div v-if="isOwner" class="toolbar">
        <RouterLink class="btn btn-ghost" :to="{ name: 'album-edit', params: { id: albumId } }"><AppIcon name="edit" />修改相册</RouterLink>
        <button type="button" class="btn" :disabled="pending" aria-describedby="upload-requirements" @click="picker?.click()"><AppIcon name="upload" />上传图片</button>
        <input ref="picker" type="file" accept=".jpg,.jpeg,.png,.gif" multiple hidden @change="selectFiles" />
        <p id="upload-requirements" class="upload-requirements">JPG、PNG 或 GIF，每张最多 10 MB</p>
      </div>
    </div>

    <p v-if="pending" class="notice info" role="status"><span class="spinner"></span>正在上传第 {{ current }} / {{ total }} 张照片</p>
    <p v-else-if="uploaded" class="notice success" role="status"><AppIcon name="check" />已上传 {{ uploaded }} 张照片</p>
    <div v-if="uploadErrors.length" class="notice danger upload-errors" role="alert">
      <AppIcon name="alert" />
      <div>
        <strong>部分图片上传失败</strong>
        <ul><li v-for="(error, index) in uploadErrors" :key="index">{{ error }}</li></ul>
        <button v-if="retryItems.length" class="btn btn-ghost" type="button" :disabled="pending" @click="upload(retryItems)">重试失败项</button>
      </div>
    </div>

    <div v-if="photoError" class="empty surface" role="alert">
      <AppIcon name="alert" /><strong>照片加载失败</strong>
      <button type="button" class="btn btn-ghost" @click="loadPhotos">重新加载</button>
    </div>
    <div v-else-if="!photos.length" class="empty surface">
      <AppIcon name="image" /><strong>相册里还没有照片</strong>
      <button v-if="isOwner" type="button" class="btn btn-ghost" :disabled="pending" aria-describedby="upload-requirements" @click="picker?.click()">选择照片</button>
    </div>
    <div v-else class="photo-grid" aria-label="相册照片">
      <RouterLink v-for="(photo, index) in photos" :key="photo.id"
        class="photo-tile" :to="{ name: 'photo-detail', params: { id: photo.id } }"
        :aria-label="`查看第 ${index + 1} 张照片`">
        <img v-if="!failedImages.has(photo.id)" :src="photo.thumbnail_url" alt="" loading="lazy" decoding="async"
          @error="failedImages.add(photo.id)" />
        <span v-else class="photo-missing"><AppIcon name="image" />无法加载</span>
        <span class="photo-open photo-control"><AppIcon name="expand" /></span>
      </RouterLink>
    </div>
  </template>
</template>
