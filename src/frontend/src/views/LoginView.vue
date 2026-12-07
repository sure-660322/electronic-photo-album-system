<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { ApiError } from '@/api/client'
import AppIcon from '@/components/AppIcon.vue'
import AuthLayout from '@/components/AuthLayout.vue'
import PasswordInput from '@/components/PasswordInput.vue'
import { useSession } from '@/stores/session'

const { login } = useSession()
const router = useRouter()
const route = useRoute()
const username = ref(typeof route.query.username === 'string' ? route.query.username : '')
const password = ref('')
const message = ref('')
const pending = ref(false)

async function submit() {
  message.value = ''
  if (!username.value.trim()) {
    message.value = '请输入用户名。'
    return
  }
  pending.value = true
  try {
    const user = await login(username.value.trim(), password.value)
    const redirect = route.query.redirect
    const safeRedirect = typeof redirect === 'string' && redirect.startsWith('/') && !redirect.startsWith('//')
      && !router.resolve(redirect).meta.public
    const home = user.role === 'admin' ? 'categories' : 'albums'
    await router.replace(safeRedirect ? redirect : { name: home })
  } catch (error) {
    message.value = error instanceof ApiError ? error.message : '登录失败，请稍后重试。'
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <AuthLayout>
    <div class="auth-heading">
      <h1 id="auth-title">登录相册</h1>
    </div>
    <p v-if="route.query.registered === '1'" class="notice success" role="status">
      <AppIcon name="check" />账户已创建，请登录。
    </p>
    <p v-if="route.query.expired === '1'" class="notice info" role="status">
      <AppIcon name="alert" />会话已过期，请重新登录。
    </p>
    <form class="auth-form" @submit.prevent="submit">
      <div class="field">
        <label for="username">用户名</label>
        <input id="username" v-model="username" autocomplete="username" required />
      </div>
      <div class="field">
        <label for="password">密码</label>
        <PasswordInput id="password" v-model="password" autocomplete="current-password" />
      </div>
      <p v-if="message" class="notice danger" role="alert"><AppIcon name="alert" />{{ message }}</p>
      <button class="btn auth-submit" type="submit" :disabled="pending">
        {{ pending ? '正在登录…' : '登录' }}<AppIcon name="arrow" />
      </button>
    </form>
    <p class="auth-switch">还没有账户？ <RouterLink :to="{ name: 'register' }">注册</RouterLink></p>
  </AuthLayout>
</template>
