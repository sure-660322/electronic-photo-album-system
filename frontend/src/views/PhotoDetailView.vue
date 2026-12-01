<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { ApiError, api, type Photo, type PhotoDetail } from '@/api/client'
import AppIcon from '@/components/AppIcon.vue'

const photoId = Number(useRoute().params.id)
const router = useRouter()
const detail = ref<PhotoDetail>()
const photos = ref<Photo[]>([])
const message = ref('')
const loading = ref(true)
const imageError = ref(false)
const unavailable = ref(false)
const position = computed(() => photos.value.findIndex(photo => photo.id === photoId))
const previous = computed(() => position.value > 0 ? photos.value[position.value - 1] : undefined)
const next = computed(() => position.value >= 0 ? photos.value[position.value + 1] : undefined)
const back = computed(() => detail.value
  ? { name: 'album-detail', params: { id: detail.value.photo.album_id } }
  : { name: 'albums' })
const displayDate = new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' })

async function loadPhoto() {
  loading.value = true
  imageError.value = false
  unavailable.value = false
  message.value = ''
  try {
    detail.value = await api.get<PhotoDetail>(`/api/photos/${photoId}`)
    const { items } = await api.get<{ items: Photo[] }>(`/api/albums/${detail.value.photo.album_id}/photos`)
      .catch(() => ({ items: [] }))
    photos.value = items
  } catch (error) {
    unavailable.value = error instanceof ApiError && error.status === 404
    message.value = unavailable.value ? '照片不可访问' : '照片加载失败，请重试。'
  } finally {
    loading.value = false
  }
}

function onKey(event: KeyboardEvent) {
  if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return
  const photo = event.key === 'ArrowLeft' ? previous.value : event.key === 'ArrowRight' ? next.value : undefined
  if (photo) {
    event.preventDefault()
    void router.push({ name: 'photo-detail', params: { id: photo.id } })
  }
}

onMounted(() => {
  void loadPhoto()
  window.addEventListener('keydown', onKey)
})
onUnmounted(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <RouterLink :to="back" class="back-link"><AppIcon name="back" />{{ detail ? '返回相册' : '浏览相册' }}</RouterLink>
  <div v-if="loading" class="empty glass" role="status"><span class="spinner"></span>正在加载照片</div>
  <div v-else-if="message" class="empty glass" role="alert">
    <AppIcon name="alert" /><strong>{{ message }}</strong>
    <button v-if="!unavailable" type="button" class="btn btn-ghost" @click="loadPhoto">重新加载</button>
  </div>
  <template v-else-if="detail">
    <div class="viewer-top page-top">
      <div>
        <h1>照片详情</h1>
        <p v-if="position >= 0">第 {{ position + 1 }} 张，共 {{ photos.length }} 张</p>
      </div>
      <a class="btn btn-ghost" :href="detail.original_url" target="_blank" rel="noopener">
        <AppIcon name="expand" />打开原图
      </a>
    </div>
    <figure class="photo-viewer">
      <div class="photo-stage">
        <img v-if="!imageError" :src="detail.original_url" :alt="`由 ${detail.photo.uploader.username} 上传的照片`"
          @error="imageError = true" />
        <p v-else class="photo-missing" role="alert"><AppIcon name="image" />原图暂时无法加载</p>
        <RouterLink v-if="previous" class="viewer-step previous photo-glass" aria-label="上一张"
          :to="{ name: 'photo-detail', params: { id: previous.id } }"><AppIcon name="left" /></RouterLink>
        <RouterLink v-if="next" class="viewer-step next photo-glass" aria-label="下一张"
          :to="{ name: 'photo-detail', params: { id: next.id } }"><AppIcon name="right" /></RouterLink>
      </div>
      <figcaption class="viewer-caption glass">
        <span class="avatar" aria-hidden="true">{{ detail.photo.uploader.username.slice(0, 1).toUpperCase() }}</span>
        <div>
          <strong>{{ detail.photo.uploader.username }}</strong>
          <time :datetime="detail.photo.created_at">{{ displayDate.format(new Date(detail.photo.created_at)) }}</time>
        </div>
        <p v-if="detail.like.like_count" class="viewer-likes">{{ detail.like.like_count }} 个赞</p>
      </figcaption>
    </figure>
    <section v-if="detail.comments.length" class="comments glass" aria-label="照片评论">
      <h2>评论</h2>
      <article v-for="comment in detail.comments" :key="comment.id">
        <strong>{{ comment.author.username }}</strong>
        <time :datetime="comment.created_at">{{ displayDate.format(new Date(comment.created_at)) }}</time>
        <p>{{ comment.body }}</p>
      </article>
    </section>
  </template>
</template>
