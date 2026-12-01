<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { api, type Album } from '@/api/client'
import AlbumCard from '@/components/AlbumCard.vue'
import AppIcon from '@/components/AppIcon.vue'
import { useSession } from '@/stores/session'

const props = defineProps<{ mine?: boolean }>()
const { state } = useSession()
const albums = ref<Album[]>([])
const loading = ref(true)
const failed = ref(false)
const query = ref('')
const category = ref('')
const sort = ref('updated')
const visibility = ref('')

const categories = computed(() => [...new Set(albums.value.map(album => album.category.name))]
  .sort((a, b) => a.localeCompare(b, 'zh-CN')))
const filtered = computed(() => {
  const term = query.value.trim().toLocaleLowerCase()
  return albums.value.filter((album) =>
    (!category.value || album.category.name === category.value)
    && (!visibility.value || album.visibility === visibility.value)
    && (!term || album.name.toLocaleLowerCase().includes(term)))
    .sort((a, b) => sort.value === 'name'
      ? a.name.localeCompare(b.name, 'zh-CN')
      : Date.parse(b.updated_at) - Date.parse(a.updated_at) || b.id - a.id)
})
const featured = computed(() => albums.value.find(album => album.visibility === 'public'))

async function loadAlbums() {
  failed.value = false
  loading.value = true
  try {
    const { items } = await api.get<{ items: Album[] }>(`/api/albums?scope=${props.mine ? 'mine' : 'visible'}`)
    albums.value = items
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
}

function resetFilters() {
  query.value = ''
  category.value = ''
  visibility.value = ''
}

onMounted(loadAlbums)
</script>

<template>
  <div class="page-top">
    <div>
      <h1>{{ mine ? '我的相册' : '浏览相册' }}</h1>
    </div>
    <RouterLink v-if="state.user?.role === 'member'" :to="{ name: 'album-new' }" class="btn">
      <AppIcon name="plus" />创建相册
    </RouterLink>
  </div>

  <div v-if="!mine" class="library-hero">
    <div v-if="featured" class="hero-content">
      <h2>{{ featured.name }}</h2>
      <RouterLink class="btn photo-glass" :to="{ name: 'album-detail', params: { id: featured.id } }">
        查看相册 <AppIcon name="arrow" />
      </RouterLink>
    </div>
  </div>

  <section class="library-section" aria-labelledby="album-collection">
    <div class="section-head">
      <h2 id="album-collection">相册列表</h2>
      <span v-if="!loading && !failed" class="count-chip" aria-live="polite">{{ filtered.length }} 本相册</span>
    </div>

    <div v-if="albums.length" class="filter-bar">
      <label class="search-control glass">
        <AppIcon name="search" />
        <input v-model="query" type="search" aria-label="搜索相册名称" placeholder="搜索相册名称" />
      </label>
      <div class="filter-controls">
        <label class="select-control glass">
          <select v-model="category" aria-label="筛选类别">
            <option value="">全部类别</option>
            <option v-for="name in categories" :key="name" :value="name">{{ name }}</option>
          </select>
          <AppIcon name="down" />
        </label>
        <label v-if="mine" class="select-control glass">
          <select v-model="visibility" aria-label="按公开状态筛选">
            <option value="">公开状态</option>
            <option value="public">公开</option>
            <option value="private">私有</option>
          </select>
          <AppIcon name="down" />
        </label>
        <label class="select-control glass">
          <AppIcon name="sort" />
          <select v-model="sort" aria-label="相册排序">
            <option value="updated">最近更新</option>
            <option value="name">按名称</option>
          </select>
          <AppIcon name="down" />
        </label>
      </div>
    </div>

    <div v-if="loading" class="empty glass" role="status"><span class="spinner"></span>正在加载相册</div>
    <div v-else-if="failed" class="empty glass" role="alert">
      <AppIcon name="alert" /><strong>相册加载失败</strong>
      <button type="button" class="btn btn-ghost" @click="loadAlbums">重新加载</button>
    </div>
    <div v-else-if="!filtered.length" class="empty glass">
      <AppIcon name="albums" />
      <strong>{{ albums.length ? '没有匹配的相册' : '暂无相册' }}</strong>
      <button v-if="albums.length" type="button" class="btn btn-ghost" @click="resetFilters">清除筛选</button>
      <RouterLink v-else-if="mine" class="btn" :to="{ name: 'album-new' }"><AppIcon name="plus" />创建相册</RouterLink>
    </div>
    <div v-else class="album-grid">
      <AlbumCard v-for="album in filtered" :key="album.id" :album="album" />
    </div>
  </section>
</template>
