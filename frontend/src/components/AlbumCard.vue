<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'

import { api, type Album, type Photo } from '@/api/client'
import AppIcon from '@/components/AppIcon.vue'
import { useLibraryState } from '@/stores/library'

const props = defineProps<{ album: Album; trackFocus?: 'browse' | 'mine' }>()
const target = ref<HTMLElement | null>(null)
const cover = ref('')
const count = ref<number | null>(null)
let observer: IntersectionObserver | undefined
const library = props.trackFocus ? useLibraryState(props.trackFocus) : undefined

async function loadCover() {
  try {
    const { items } = await api.get<{ items: Photo[] }>(`/api/albums/${props.album.id}/photos`)
    cover.value = items[0]?.thumbnail_url ?? ''
    count.value = items.length
  } catch {
    // 封面读取失败时保持占位，相册仍可进入。
  }
}

function remember() {
  library?.rememberFocus(props.album.id)
}

onMounted(() => {
  if (!target.value || !('IntersectionObserver' in window)) {
    void loadCover()
    return
  }
  observer = new IntersectionObserver(([entry]) => {
    if (!entry?.isIntersecting) return
    observer?.disconnect()
    void loadCover()
  }, { rootMargin: '120px' })
  observer.observe(target.value)
})

onBeforeUnmount(() => observer?.disconnect())
</script>

<template>
  <article ref="target" class="album-card" :data-album-id="album.id" tabindex="-1"
    @focusin="remember" @click="remember">
    <RouterLink :to="{ name: 'album-detail', params: { id: album.id } }" class="album-link">
      <div class="album-cover">
        <img v-if="cover" :src="cover" alt="" decoding="async" @error="cover = ''" />
        <AppIcon v-else name="image" class="cover-placeholder" />
      </div>
      <div class="album-caption">
        <h3>{{ album.name }}</h3>
        <div class="album-meta">
          <span>{{ album.category.name }}</span>
          <span v-if="count !== null">{{ count }} 张照片</span>
          <span class="visibility-badge">
            <AppIcon :name="album.visibility === 'private' ? 'lock' : 'globe'" />
            {{ album.visibility === 'private' ? '私有' : '公开' }}
          </span>
        </div>
      </div>
    </RouterLink>
  </article>
</template>
