<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { ApiError, api, type Photo, type PhotoDetail } from '@/api/client'
import AppIcon from '@/components/AppIcon.vue'

const photoId = ref(Number(useRoute().params.id))
const router = useRouter()
const detail = ref<PhotoDetail>()
const photos = ref<Photo[]>([])
const message = ref('')
const loading = ref(true)
const imageLoaded = ref(false)
const unavailable = ref(false)
const position = computed(() => photos.value.findIndex(photo => photo.id === photoId.value))
const previous = computed(() => position.value > 0 ? photos.value[position.value - 1] : undefined)
const next = computed(() => position.value >= 0 && position.value < photos.value.length - 1
  ? photos.value[position.value + 1]
  : undefined)
const back = computed(() => detail.value
  ? { name: 'album-detail', params: { id: detail.value.photo.album_id } }
  : { name: 'albums' })
const displayDate = new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' })

async function loadPhoto() {
  loading.value = true
  imageLoaded.value = false
  unavailable.value = false
  message.value = ''
  try {
    detail.value = await api.get<PhotoDetail>(`/api/photos/${photoId.value}`)
    const { items } = await api.get<{ items: Photo[] }>(`/api/albums/${detail.value.photo.album_id}/photos`)
      .catch(() => ({ items: [] as Photo[] }))
    photos.value = items
  } catch (error) {
    unavailable.value = error instanceof ApiError && error.status === 404
    message.value = unavailable.value ? '照片不可访问' : '照片加载失败，请重试。'
  } finally {
    loading.value = false
  }
}

function go(target: Photo | undefined) {
  if (target) void router.push({ name: 'photo-detail', params: { id: target.id } })
}

function onKey(event: KeyboardEvent) {
  if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return
  // 输入评论时方向键用于编辑，不翻页。
  const element = event.target as HTMLElement
  if (element.tagName === 'INPUT' || element.tagName === 'TEXTAREA' || element.isContentEditable) return
  const photo = event.key === 'ArrowLeft' ? previous.value : event.key === 'ArrowRight' ? next.value : undefined
  if (photo) {
    event.preventDefault()
    go(photo)
  }
}

watch(photoId, () => void loadPhoto())
onMounted(() => {
  void loadPhoto()
  window.addEventListener('keydown', onKey)
})
onUnmounted(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <div class="viewer-top page-top">
    <div>
      <RouterLink :to="back" class="back-link"><AppIcon name="back" />{{ detail ? '返回相册' : '浏览相册' }}</RouterLink>
      <h1>照片详情</h1>
      <p v-if="position >= 0">第 {{ position + 1 }} 张，共 {{ photos.length }} 张</p>
    </div>
    <a v-if="detail" class="btn btn-ghost" :href="detail.original_url" target="_blank" rel="noopener">
      <AppIcon name="expand" />打开原图
    </a>
  </div>

  <div v-if="loading" class="empty" role="status"><span class="spinner"></span>正在加载照片</div>
  <div v-else-if="message" class="empty" role="alert">
    <AppIcon name="alert" /><strong>{{ message }}</strong>
    <RouterLink v-if="unavailable" class="btn btn-ghost" :to="{ name: 'albums' }">返回相册列表</RouterLink>
    <button v-else type="button" class="btn btn-ghost" @click="loadPhoto">重新加载</button>
  </div>
  <template v-else-if="detail">
    <figure class="photo-viewer">
      <div class="photo-stage">
        <img v-show="imageLoaded" :class="{ loaded: imageLoaded }" :src="detail.original_url"
          :alt="`由 ${detail.photo.uploader.username} 上传的照片`"
          @load="imageLoaded = true" @error="imageLoaded = false" />
        <p v-if="!imageLoaded" class="photo-missing-dark" role="status">
          <AppIcon name="image" />原图暂时无法加载
        </p>
        <button type="button" class="viewer-step previous" :aria-disabled="!previous" :disabled="!previous"
          aria-label="上一张" @click="go(previous)"><AppIcon name="left" /></button>
        <button type="button" class="viewer-step next" :aria-disabled="!next" :disabled="!next"
          aria-label="下一张" @click="go(next)"><AppIcon name="right" /></button>
      </div>
      <nav v-if="photos.length > 1" class="thumb-strip" aria-label="同册照片">
        <RouterLink v-for="photo in photos" :key="photo.id"
          :class="{ current: photo.id === photoId }"
          :to="{ name: 'photo-detail', params: { id: photo.id } }"
          :aria-label="`查看照片 ${photo.id}`">
          <img :src="photo.thumbnail_url" alt="" loading="lazy" decoding="async" />
        </RouterLink>
      </nav>
    </figure>

    <div class="viewer-info">
      <div class="who">
        <span class="avatar" aria-hidden="true">{{ detail.photo.uploader.username.slice(0, 1).toUpperCase() }}</span>
        <div>
          <strong>{{ detail.photo.uploader.username }}</strong>
          <time :datetime="detail.photo.created_at">{{ displayDate.format(new Date(detail.photo.created_at)) }}</time>
        </div>
      </div>
      <!-- 点赞写入在 #40 接入；此处按设计方案预留位置与状态展示。 -->
      <span class="like-button" :class="{ liked: detail.like.liked }" aria-label="点赞状态">
        <AppIcon name="heart" />{{ detail.like.liked ? '已赞' : '点赞' }} {{ detail.like.like_count }}
      </span>
    </div>

    <section class="comments" aria-label="照片评论">
      <h2>评论（{{ detail.comments.length }}）</h2>
      <p class="like-hint">评论发表与删除在 #40 与评论模块联调后开放。</p>
      <article v-for="comment in detail.comments" :key="comment.id">
        <div class="comment-head">
          <strong>{{ comment.author.username }}</strong>
          <time :datetime="comment.created_at">{{ displayDate.format(new Date(comment.created_at)) }}</time>
        </div>
        <p>{{ comment.body }}</p>
      </article>
      <p v-if="!detail.comments.length" class="like-hint">还没有评论。</p>
    </section>
  </template>
</template>
