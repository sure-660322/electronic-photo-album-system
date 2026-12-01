<script setup lang="ts">
import { onBeforeUnmount, onMounted, reactive, ref } from 'vue'

import { ApiError, api, type Category } from '@/api/client'
import AppIcon from '@/components/AppIcon.vue'

const categories = ref<Category[]>([])
const loading = ref(true)
const failed = ref(false)

const dialog = ref<'add' | 'edit' | null>(null)
const editTarget = ref<Category | null>(null)
const form = reactive({ name: '' })
const fieldError = ref('')
const pending = ref(false)

const deleteTarget = ref<Category | null>(null)
const deleteError = ref('')
const deleting = ref(false)

async function load() {
  failed.value = false
  loading.value = true
  try {
    const { items } = await api.get<{ items: Category[] }>('/api/categories')
    categories.value = items
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
}

function openAdd() {
  form.name = ''
  fieldError.value = ''
  editTarget.value = null
  dialog.value = 'add'
  focusName()
}

function openEdit(category: Category) {
  form.name = category.name
  fieldError.value = ''
  editTarget.value = category
  dialog.value = 'edit'
  focusName()
}

function focusName() {
  requestAnimationFrame(() => document.getElementById('category-name-input')?.focus())
}

function closeDialog() {
  dialog.value = null
  editTarget.value = null
}

function missingApi(error: unknown): string {
  // 类别写入接口由类别与评论模块提供，尚未合入时给出明确提示。
  return error instanceof ApiError && error.status === 404
    ? '类别写入接口暂未就绪（待后端联调）。'
    : ''
}

async function submit() {
  fieldError.value = ''
  const name = form.name.trim()
  if (!name) {
    fieldError.value = '请输入类别名称。'
    return
  }
  if (dialog.value === 'edit' && editTarget.value && name === editTarget.value.name) {
    closeDialog()
    return
  }
  pending.value = true
  try {
    if (dialog.value === 'add') {
      await api.post<Category>('/api/categories', { name })
    } else if (editTarget.value) {
      await api.put<Category>(`/api/categories/${editTarget.value.id}`, { name })
    }
    closeDialog()
    await load()
  } catch (error) {
    if (error instanceof ApiError) {
      if (error.field === 'name') fieldError.value = error.message
      else fieldError.value = missingApi(error) || error.message
    } else {
      fieldError.value = '保存失败，请稍后重试。'
    }
  } finally {
    pending.value = false
  }
}

function askDelete(category: Category) {
  deleteTarget.value = category
  deleteError.value = ''
}

async function confirmDelete() {
  const target = deleteTarget.value
  if (!target) return
  deleting.value = true
  deleteError.value = ''
  try {
    await api.delete(`/api/categories/${target.id}`)
    deleteTarget.value = null
    await load()
  } catch (error) {
    if (error instanceof ApiError && error.code === 'CATEGORY_IN_USE') {
      deleteError.value = `「${target.name}」下仍有相册，无法删除。`
    } else if (error instanceof ApiError) {
      deleteError.value = missingApi(error) || error.message
    } else {
      deleteError.value = '删除失败，请稍后重试。'
    }
  } finally {
    deleting.value = false
  }
}

function onKey(event: KeyboardEvent) {
  if (event.key !== 'Escape') return
  if (deleteTarget.value) deleteTarget.value = null
  else if (dialog.value) closeDialog()
}

onMounted(() => {
  void load()
  document.addEventListener('keydown', onKey, true)
})
onBeforeUnmount(() => document.removeEventListener('keydown', onKey, true))
</script>

<template>
  <div class="page-top">
    <div class="page-title-row">
      <h1>相册类别</h1>
      <span v-if="!loading && !failed" class="count-chip">{{ categories.length }} 个类别</span>
    </div>
    <button type="button" class="btn" @click="openAdd"><AppIcon name="plus" />添加类别</button>
  </div>

  <div class="surface category-panel">
    <div v-if="loading" class="empty" role="status"><span class="spinner"></span>正在加载类别</div>
    <div v-else-if="failed" class="empty" role="alert">
      <AppIcon name="alert" /><strong>类别加载失败</strong>
      <button type="button" class="btn btn-ghost" @click="load">重新加载</button>
    </div>
    <table v-else class="category-table">
      <thead>
        <tr><th scope="col">类别名称</th><th scope="col" class="row-actions">操作</th></tr>
      </thead>
      <tbody>
        <tr v-for="category in categories" :key="category.id">
          <td>{{ category.name }}</td>
          <td class="row-actions">
            <button type="button" class="btn btn-ghost" @click="openEdit(category)">修改</button>
            <button type="button" class="btn btn-ghost" @click="askDelete(category)">删除</button>
          </td>
        </tr>
        <tr v-if="!categories.length">
          <td colspan="2" class="like-hint">还没有类别。</td>
        </tr>
      </tbody>
    </table>
  </div>
  <p class="like-hint" style="margin-top: 12px">被相册引用的类别无法删除。</p>

  <div v-if="dialog" class="modal-mask" @click.self="closeDialog">
    <div class="modal" role="dialog" aria-modal="true" :aria-labelledby="dialog === 'add' ? 'category-add-title' : 'category-edit-title'">
      <h2 :id="dialog === 'add' ? 'category-add-title' : 'category-edit-title'">
        {{ dialog === 'add' ? '添加类别' : '修改类别' }}
      </h2>
      <form @submit.prevent="submit">
        <div class="field">
          <label for="category-name-input">类别名称（1–50 字符）</label>
          <input id="category-name-input" v-model="form.name" maxlength="50" required
            :aria-invalid="!!fieldError || undefined" />
          <p v-if="fieldError" class="field-error" role="alert">{{ fieldError }}</p>
        </div>
        <div class="form-actions">
          <button class="btn btn-ghost" type="button" @click="closeDialog">取消</button>
          <button class="btn" type="submit" :disabled="pending">
            {{ pending ? '正在保存…' : dialog === 'add' ? '添加类别' : '保存修改' }}
          </button>
        </div>
      </form>
    </div>
  </div>

  <div v-if="deleteTarget" class="modal-mask" @click.self="deleteTarget = null">
    <div class="modal" role="alertdialog" aria-modal="true" aria-labelledby="category-delete-title">
      <h2 id="category-delete-title">删除类别</h2>
      <p style="font-size: 16px; line-height: 24px">
        确定删除类别 <strong>「{{ deleteTarget.name }}」</strong>吗？该操作不可恢复。
      </p>
      <p v-if="deleteError" class="notice danger" role="alert"><AppIcon name="alert" />{{ deleteError }}</p>
      <div class="form-actions">
        <button class="btn btn-ghost" type="button" @click="deleteTarget = null">取消</button>
        <button class="btn btn-danger" type="button" :disabled="deleting" @click="confirmDelete">
          {{ deleting ? '正在删除…' : '删除类别' }}
        </button>
      </div>
    </div>
  </div>
</template>
