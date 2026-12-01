<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'

import { ApiError } from '@/api/client'
import AppIcon from '@/components/AppIcon.vue'
import AuthLayout from '@/components/AuthLayout.vue'
import PasswordInput from '@/components/PasswordInput.vue'
import { useSession } from '@/stores/session'

const { register } = useSession()
const router = useRouter()
const form = reactive({ username: '', email: '', password: '', password_confirmation: '' })
const errors = ref<Record<string, string>>({})
const message = ref('')
const pending = ref(false)

async function submit() {
  errors.value = {}
  message.value = ''
  if (!form.username.trim()) errors.value.username = '请输入用户名。'
  if (form.password.length < 8 || form.password.length > 128) errors.value.password = '请输入 8–128 位密码。'
  if (form.password !== form.password_confirmation) errors.value.password_confirmation = '两次输入的密码不同。'
  if (Object.keys(errors.value).length) return
  pending.value = true
  try {
    await register({ ...form, username: form.username.trim(), email: form.email.trim() })
    await router.replace({ name: 'login', query: { registered: '1', username: form.username.trim() } })
  } catch (error) {
    if (error instanceof ApiError && error.field && error.field in form) {
      errors.value[error.field] = error.message
    } else {
      message.value = error instanceof ApiError ? error.message : '注册失败，请稍后重试。'
    }
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <AuthLayout>
    <div class="auth-heading">
      <h1 id="auth-title">创建账户</h1>
    </div>
    <form class="auth-form" @submit.prevent="submit">
      <div class="field">
        <label for="username">用户名</label>
        <input id="username" v-model="form.username" autocomplete="username" required
          :aria-invalid="!!errors.username || undefined" :aria-describedby="errors.username ? 'username-error' : undefined" />
        <p v-if="errors.username" id="username-error" class="field-error" role="alert">{{ errors.username }}</p>
      </div>
      <div class="field">
        <label for="email">邮箱</label>
        <input id="email" v-model="form.email" type="email" autocomplete="email" required
          :aria-invalid="!!errors.email || undefined" :aria-describedby="errors.email ? 'email-error' : undefined" />
        <p v-if="errors.email" id="email-error" class="field-error" role="alert">{{ errors.email }}</p>
      </div>
      <div class="field">
        <label for="password">密码（8–128 位）</label>
        <PasswordInput id="password" v-model="form.password" autocomplete="new-password"
          :invalid="!!errors.password" :described-by="errors.password ? 'password-error' : undefined" />
        <p v-if="errors.password" id="password-error" class="field-error" role="alert">{{ errors.password }}</p>
      </div>
      <div class="field">
        <label for="password_confirmation">确认密码</label>
        <PasswordInput id="password_confirmation" v-model="form.password_confirmation" autocomplete="new-password"
          :invalid="!!errors.password_confirmation" :described-by="errors.password_confirmation ? 'confirm-error' : undefined" />
        <p v-if="errors.password_confirmation" id="confirm-error" class="field-error" role="alert">{{ errors.password_confirmation }}</p>
      </div>
      <p v-if="message" class="notice danger" role="alert"><AppIcon name="alert" />{{ message }}</p>
      <button class="btn auth-submit" type="submit" :disabled="pending">
        {{ pending ? '正在注册…' : '注册' }}<AppIcon name="arrow" />
      </button>
    </form>
    <p class="auth-switch">已有账户？ <RouterLink :to="{ name: 'login' }">登录</RouterLink></p>
  </AuthLayout>
</template>
