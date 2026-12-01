<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { ApiError, api, type Album, type Category } from '@/api/client'
import AppIcon from '@/components/AppIcon.vue'

const route = useRoute()
const router = useRouter()
const albumId = route.name === 'album-edit' ? Number(route.params.id) : null
const title = albumId ? '修改相册' : '创建相册'
// 从列表或详情页内打开时以浮层呈现；直接访问地址时居中呈现同一表单。
const overlay = ref(!!window.history.state.back)
const back = computed(() => albumId
  ? { name: 'album-detail', params: { id: albumId } }
  : { name: 'my-albums' })
const categories = ref<Category[]>([])
const form = reactive({ name: '', category_id: 0, visibility: 'public' as Album['visibility'] })
const version = ref<number>()
const errors = ref<Record<string, string>>({})
const loadError = ref('')
const message = ref('')
const notice = ref('')
const loading = ref(true)
const pending = ref(false)

async function loadCategories() {
  const data = await api.get<{ items: Category[] }>('/api/categories')
  categories.value = data.items
}

async function loadForm() {
  loading.value = true
  loadError.value = ''
  try {
    const album = albumId
      ? await api.get<Album>(`/api/albums/${albumId}?scope=mine`)
      : null
    await loadCategories()
    form.name = album?.name ?? ''
    form.category_id = album?.category.id ?? categories.value[0]?.id ?? 0
    form.visibility = album?.visibility ?? 'public'
    version.value = album?.version
  } catch (error) {
    loadError.value = error instanceof ApiError ? error.message : '相册设置加载失败，请重试。'
  } finally {
    loading.value = false
  }
}

async function submit() {
  message.value = ''
  notice.value = ''
  errors.value = {}
  const name = form.name.trim()
  if (!name) errors.value.name = '请输入相册名称。'
  if (!form.category_id) errors.value.category_id = '请选择相册类别。'
  if (Object.keys(errors.value).length) return

  pending.value = true
  try {
    const payload = { ...form, name }
    const album = albumId
      ? await api.put<Album>(`/api/albums/${albumId}`, { ...payload, version: version.value })
      : await api.post<Album>('/api/albums', payload)
    await router.push({ name: 'album-detail', params: { id: album.id } })
  } catch (error) {
    if (error instanceof ApiError) {
      try {
        if (error.code === 'ALBUM_VERSION_CONFLICT' && albumId) {
          const current = await api.get<Album>(`/api/albums/${albumId}?scope=mine`)
          version.value = current.version
          notice.value = `相册已更新。当前为「${current.name}」 · ${current.category.name} · ${current.visibility === 'public' ? '公开' : '私有'}。请核对后再保存。`
        } else if (error.code === 'CATEGORY_UNAVAILABLE') {
          await loadCategories()
          form.category_id = 0
          errors.value.category_id = '该类别已不可用，请重新选择。'
        } else if (error.field && error.field in form) {
          errors.value[error.field] = error.message
        } else {
          message.value = error.message
        }
      } catch {
        message.value = '无法获取最新设置，请稍后重试。'
      }
    } else {
      message.value = '保存失败，请稍后重试。'
    }
  } finally {
    pending.value = false
  }
}

onMounted(() => {
  void loadForm()
  if (overlay.value) {
    document.getElementById('album-name')?.focus()
    document.addEventListener('keydown', onOverlayKey, true)
  }
})
onBeforeUnmount(() => document.removeEventListener('keydown', onOverlayKey, true))

function onOverlayKey(event: KeyboardEvent) {
  if (event.key === 'Escape' && overlay.value) {
    event.stopPropagation()
    void router.back()
  }
}
</script>

<template>
  <div :class="overlay ? 'modal-mask' : 'form-page'">
    <div v-if="!overlay">
      <RouterLink :to="back" class="back-link"><AppIcon name="back" />{{ albumId ? '返回相册' : '我的相册' }}</RouterLink>
      <div class="page-top">
        <div>
          <h1>{{ title }}</h1>
        </div>
      </div>
    </div>
    <div class="modal" :class="{ 'modal-plain': !overlay }">
      <h2 v-if="overlay">{{ title }}</h2>
      <div v-if="loading" class="empty" role="status"><span class="spinner"></span>正在加载</div>
      <div v-else-if="loadError" class="empty" role="alert">
        <AppIcon name="alert" /><strong>{{ loadError }}</strong>
        <button type="button" class="btn btn-ghost" @click="loadForm">重新加载</button>
      </div>
      <form v-else @submit.prevent="submit">
        <div class="field">
          <label for="album-name">相册名称</label>
          <input id="album-name" v-model="form.name" maxlength="100" placeholder="例如：周末去看海" required
            :aria-invalid="!!errors.name || undefined" :aria-describedby="errors.name ? 'name-error' : undefined" />
          <p v-if="errors.name" id="name-error" class="field-error" role="alert">{{ errors.name }}</p>
        </div>
        <div class="field">
          <label for="category">类别</label>
          <div class="field-select">
            <select id="category" v-model.number="form.category_id" :disabled="!categories.length"
              :aria-invalid="!!errors.category_id || undefined"
              :aria-describedby="errors.category_id || !categories.length ? 'category-error' : undefined">
              <option :value="0" disabled>请选择类别</option>
              <option v-for="category in categories" :key="category.id" :value="category.id">{{ category.name }}</option>
            </select>
            <AppIcon name="down" />
          </div>
          <p v-if="errors.category_id || !categories.length" id="category-error" class="field-error" role="alert">
            {{ errors.category_id || '暂无可用类别，请联系管理员。' }}
          </p>
        </div>
        <fieldset class="visibility-field">
          <legend>谁可以看</legend>
          <div class="visibility-choices">
            <label class="visibility-choice" :class="{ selected: form.visibility === 'public' }">
              <input v-model="form.visibility" type="radio" name="visibility" value="public" />
              <AppIcon name="globe" />
              <span><strong>公开</strong><small>所有登录用户可浏览</small></span>
            </label>
            <label class="visibility-choice" :class="{ selected: form.visibility === 'private' }">
              <input v-model="form.visibility" type="radio" name="visibility" value="private" />
              <AppIcon name="lock" />
              <span><strong>私有</strong><small>仅自己可浏览</small></span>
            </label>
          </div>
        </fieldset>
        <p v-if="notice" class="notice info" role="status"><AppIcon name="alert" />{{ notice }}</p>
        <p v-if="message" class="notice danger" role="alert"><AppIcon name="alert" />{{ message }}</p>
        <div class="form-actions">
          <button v-if="overlay" class="btn btn-ghost" type="button" @click="router.back()">取消</button>
          <RouterLink v-else class="btn btn-ghost" :to="back">取消</RouterLink>
          <button class="btn" type="submit" :disabled="pending || !categories.length">
            {{ pending ? '正在保存…' : albumId ? '保存修改' : '创建相册' }}
            <AppIcon :name="albumId ? 'check' : 'arrow'" />
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<style scoped>
.modal { width: min(480px, 100%); }
.modal-plain {
  width: 100%;
  box-shadow: none;
  border: 1px solid var(--line);
}
</style>
