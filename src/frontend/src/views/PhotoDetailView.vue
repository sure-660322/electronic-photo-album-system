<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { ApiError, api, type Comment, type Photo, type PhotoDetail } from '@/api/client'
import AppIcon from '@/components/AppIcon.vue'
import { useSession } from '@/stores/session'

const photoId = ref(Number(useRoute().params.id))
const router = useRouter()
const { state: session } = useSession()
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
  commentMessage.value = ''
  likeMessage.value = ''
  draft.value = ''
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

// ---- 评论与点赞（#40） ----
const draft = ref('')
const commentPending = ref(false)
const commentMessage = ref('')
const likePending = ref(false)
const likeMessage = ref('')
const deleteTarget = ref<Comment | null>(null)
const deleting = ref(false)
const deleteError = ref('')
const cancelButton = ref<HTMLElement | null>(null)
const COMMENT_MAX = 200

const canComment = computed(() => session.user?.role === 'member')
const draftLength = computed(() => draft.value.length)

async function submitComment() {
  commentMessage.value = ''
  const body = draft.value.trim()
  if (!body) {
    commentMessage.value = '请输入评论内容。'
    return
  }
  if (body.length > COMMENT_MAX) {
    commentMessage.value = `评论最多 ${COMMENT_MAX} 字，当前 ${body.length} 字。`
    return
  }
  commentPending.value = true
  try {
    const comment = await api.post<Comment>(`/api/photos/${photoId.value}/comments`, { body })
    // 最新发布的评论显示在顶部。
    detail.value?.comments.unshift(comment)
    draft.value = ''
  } catch (error) {
    // 失败保留草稿并显示原因。
    commentMessage.value = error instanceof ApiError ? error.message : '评论发表失败，请稍后重试。'
  } finally {
    commentPending.value = false
  }
}

function askDelete(comment: Comment) {
  deleteTarget.value = comment
  deleteError.value = ''
  // 删除确认默认焦点放「取消」。
  requestAnimationFrame(() => cancelButton.value?.focus())
}

async function confirmDelete() {
  const target = deleteTarget.value
  if (!target || !detail.value) return
  deleting.value = true
  deleteError.value = ''
  try {
    await api.delete(`/api/photos/${photoId.value}/comments/${target.id}`)
    detail.value.comments = detail.value.comments.filter((item) => item.id !== target.id)
    deleteTarget.value = null
  } catch (error) {
    deleteError.value = error instanceof ApiError ? error.message : '删除失败，请稍后重试。'
  } finally {
    deleting.value = false
  }
}

function isOwn(comment: Comment): boolean {
  return comment.author.id === session.user?.id
}

async function toggleLike() {
  if (!detail.value || likePending.value || !canComment.value) return
  likeMessage.value = ''
  const target = !detail.value.like.liked
  likePending.value = true
  try {
    detail.value.like = await api.put<{ liked: boolean; like_count: number }>(
      `/api/photos/${photoId.value}/like`, { liked: target },
    )
  } catch (error) {
    // 请求失败保留上次确认的状态。
    likeMessage.value = error instanceof ApiError ? error.message : '点赞操作失败，请稍后重试。'
  } finally {
    likePending.value = false
  }
}

function onKey(event: KeyboardEvent) {
  if (event.key === 'Escape' && deleteTarget.value) {
    event.stopPropagation()
    deleteTarget.value = null
    return
  }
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
      <!-- 点赞：提交中防重复，失败保留上次确认状态。 -->
      <div class="like-area">
        <span v-if="likeMessage" class="like-hint" role="alert">{{ likeMessage }}</span>
        <button
          v-if="canComment"
          type="button"
          class="like-button"
          :class="{ liked: detail.like.liked }"
          :disabled="likePending"
          :aria-pressed="detail.like.liked"
          @click="toggleLike"
        >
          <AppIcon name="thumbsUp" />{{ detail.like.liked ? '已赞' : '点赞' }} {{ detail.like.like_count }}
        </button>
        <span v-else class="like-button" :class="{ liked: detail.like.liked }" aria-label="点赞状态">
          <AppIcon name="thumbsUp" />{{ detail.like.liked ? '已赞' : '点赞' }} {{ detail.like.like_count }}
        </span>
      </div>
    </div>

    <section class="comments" aria-label="照片评论">
      <h2>评论（{{ detail.comments.length }}）</h2>
      <form v-if="canComment" class="comment-form" @submit.prevent="submitComment">
        <label class="field-label" for="comment-input">写评论</label>
        <textarea
          id="comment-input"
          v-model="draft"
          :maxlength="COMMENT_MAX"
          rows="3"
          placeholder="去除首尾空白后 1–200 字"
          :aria-invalid="!!commentMessage || undefined"
          :aria-describedby="commentMessage ? 'comment-error' : undefined"
        ></textarea>
        <div class="comment-form-actions">
          <span v-if="commentMessage" id="comment-error" class="like-hint" role="alert">{{ commentMessage }}</span>
          <span class="like-hint" aria-live="polite">{{ draftLength }} / {{ COMMENT_MAX }}</span>
          <button class="btn" type="submit" :disabled="commentPending">
            {{ commentPending ? '正在发表…' : '发表评论' }}<AppIcon name="arrow" />
          </button>
        </div>
      </form>
      <article v-for="comment in detail.comments" :key="comment.id">
        <div class="comment-head">
          <strong>{{ comment.author.username }}</strong>
          <time :datetime="comment.created_at">{{ displayDate.format(new Date(comment.created_at)) }}</time>
          <button
            v-if="isOwn(comment) && canComment"
            type="button"
            class="btn btn-ghost comment-delete"
            @click="askDelete(comment)"
          >
            <AppIcon name="trash" />删除
          </button>
        </div>
        <p>{{ comment.body }}</p>
      </article>
      <p v-if="!detail.comments.length" class="like-hint">还没有评论。</p>
    </section>

    <div v-if="deleteTarget" class="modal-mask" @click.self="deleteTarget = null">
      <div class="modal" role="alertdialog" aria-modal="true" aria-labelledby="comment-delete-title">
        <h2 id="comment-delete-title">删除评论</h2>
        <p style="font-size: 16px; line-height: 24px">确定删除这条评论吗？</p>
        <p class="notice danger" role="alert" style="margin: 0 0 4px">{{ deleteTarget.body }}</p>
        <p v-if="deleteError" class="notice danger" role="alert"><AppIcon name="alert" />{{ deleteError }}</p>
        <div class="form-actions">
          <button ref="cancelButton" class="btn btn-ghost" type="button" @click="deleteTarget = null">取消</button>
          <button class="btn btn-danger" type="button" :disabled="deleting" @click="confirmDelete">
            {{ deleting ? '正在删除…' : '删除评论' }}
          </button>
        </div>
      </div>
    </div>
  </template>
</template>
