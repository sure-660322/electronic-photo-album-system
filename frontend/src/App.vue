<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import AppIcon from '@/components/AppIcon.vue'
import { useSession } from '@/stores/session'

const { state, logout } = useSession()
const route = useRoute()
const router = useRouter()
const leaving = ref(false)
const error = ref('')
const signedIn = computed(() => state.user && !route.meta.public)
const inLibrary = computed(() => ['my-albums', 'album-new', 'album-edit'].includes(String(route.name)))

async function onLogout() {
  error.value = ''
  leaving.value = true
  try {
    await logout()
    await router.replace({ name: 'login' })
  } catch {
    error.value = '退出失败，请重试。'
  } finally {
    leaving.value = false
  }
}
</script>

<template>
  <div :class="signedIn ? 'app-shell' : 'guest-shell'">
    <a class="skip-link" href="#main-content">跳转到内容</a>
    <aside v-if="signedIn && state.user" class="sidebar glass">
      <RouterLink :to="{ name: 'albums' }" class="brand" aria-label="光屿相册首页">
        <span class="brand-icon"><AppIcon name="aperture" /></span>
        <span>光屿相册</span>
      </RouterLink>
      <nav class="app-nav" aria-label="主导航">
        <RouterLink :to="{ name: 'albums' }" :class="{ current: route.name === 'albums' }">
          <AppIcon name="compass" />浏览相册
        </RouterLink>
        <RouterLink v-if="state.user.role === 'member'" :to="{ name: 'my-albums' }" :class="{ current: inLibrary }">
          <AppIcon name="albums" />我的相册
        </RouterLink>
      </nav>
      <div class="account">
        <span class="avatar" aria-hidden="true">{{ state.user.username.slice(0, 1).toUpperCase() }}</span>
        <div class="account-meta">
          <strong>{{ state.user.username }}</strong>
          <span v-if="state.user.role === 'admin'">管理员</span>
        </div>
        <button class="icon-btn" type="button" title="退出登录" aria-label="退出登录" :disabled="leaving" @click="onLogout">
          <AppIcon name="logout" />
        </button>
      </div>
      <p v-if="error" class="account-error" role="alert">{{ error }}</p>
    </aside>

    <main id="main-content" :class="signedIn ? 'workspace' : 'auth-workspace'" tabindex="-1">
      <RouterView v-slot="{ Component, route: viewRoute }">
        <component :is="Component" :key="viewRoute.path" />
      </RouterView>
    </main>
  </div>
</template>
