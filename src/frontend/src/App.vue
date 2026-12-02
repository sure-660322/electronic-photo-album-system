<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import AppIcon from '@/components/AppIcon.vue'
import { useSession } from '@/stores/session'

const { state, logout } = useSession()
const route = useRoute()
const router = useRouter()
const leaving = ref(false)
const error = ref('')
const menuOpen = ref(false)
const menu = ref<HTMLElement | null>(null)
const trigger = ref<HTMLElement | null>(null)
const signedIn = computed(() => state.user && !route.meta.public)
const inLibrary = computed(() => ['my-albums', 'album-new', 'album-edit'].includes(String(route.name)))

function toggleMenu() {
  menuOpen.value = !menuOpen.value
}

function closeMenu(focusTrigger = false) {
  menuOpen.value = false
  if (focusTrigger) (trigger.value?.querySelector('button') as HTMLElement | null)?.focus()
}

function onKey(event: KeyboardEvent) {
  if (event.key === 'Escape' && menuOpen.value) {
    event.stopPropagation()
    closeMenu(true)
  }
}

function onPointerDown(event: PointerEvent) {
  if (menuOpen.value && menu.value && !menu.value.contains(event.target as Node)) {
    closeMenu()
  }
}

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

onMounted(() => {
  document.addEventListener('pointerdown', onPointerDown, true)
  document.addEventListener('keydown', onKey, true)
})
onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', onPointerDown, true)
  document.removeEventListener('keydown', onKey, true)
})
</script>

<template>
  <div :class="signedIn ? 'app-shell' : 'guest-shell'">
    <a class="skip-link" href="#main-content">跳转到内容</a>
    <header v-if="signedIn && state.user" class="topbar">
      <div class="topbar-inner">
        <RouterLink :to="{ name: 'albums' }" class="brand" aria-label="光屿相册，返回相册列表">
          <span class="brand-icon"><AppIcon name="aperture" /></span>
          <span>光屿相册</span>
        </RouterLink>
        <nav class="app-nav" aria-label="主导航">
          <RouterLink :to="{ name: 'albums' }" :class="{ current: route.name === 'albums' }">
            <AppIcon name="compass" /><span>浏览相册</span>
          </RouterLink>
          <RouterLink
            v-if="state.user.role === 'member'" :to="{ name: 'my-albums' }" :class="{ current: inLibrary }">
            <AppIcon name="albums" /><span>我的相册</span>
          </RouterLink>
          <RouterLink
            v-else :to="{ name: 'categories' }" :class="{ current: route.name === 'categories' }">
            <AppIcon name="tag" /><span>类别管理</span>
          </RouterLink>
        </nav>
        <div ref="menu" class="account-menu">
          <div ref="trigger">
            <button class="account-trigger" type="button" :aria-expanded="menuOpen" aria-haspopup="true"
              @click="toggleMenu">
              <span class="avatar" aria-hidden="true">{{ state.user.username.slice(0, 1).toUpperCase() }}</span>
              <span>{{ state.user.username }}</span>
              <AppIcon name="down" />
            </button>
          </div>
          <div v-if="menuOpen" class="account-popover surface" role="menu" aria-label="账户菜单">
            <div class="account-id">
              <strong>{{ state.user.username }}</strong>
              <span>{{ state.user.role === 'admin' ? '管理员' : '普通用户' }}</span>
            </div>
            <button class="menu-item" type="button" role="menuitem" :disabled="leaving" @click="onLogout">
              <AppIcon name="logout" />退出登录
            </button>
          </div>
          <p v-if="error" class="account-error" role="alert">{{ error }}</p>
        </div>
      </div>
    </header>

    <main id="main-content" :class="signedIn ? 'workspace' : 'auth-workspace'" tabindex="-1">
      <div v-if="signedIn" class="workspace-inner">
        <RouterView v-slot="{ Component, route: viewRoute }">
          <component :is="Component" :key="viewRoute.path" />
        </RouterView>
      </div>
      <RouterView v-else-if="route.meta.public" v-slot="{ Component, route: viewRoute }">
        <component :is="Component" :key="viewRoute.path" />
      </RouterView>
    </main>
  </div>
</template>
