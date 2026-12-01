<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import { api, type Album, type Photo } from '@/api/client'
import AlbumCard from '@/components/AlbumCard.vue'
import AppIcon from '@/components/AppIcon.vue'
import { useSession } from '@/stores/session'
import { useLibraryState } from '@/stores/library'

const props = defineProps<{ mine?: boolean }>()
const { state: session } = useSession()
const library = useLibraryState(props.mine ? 'mine' : 'browse')

const albums = ref<Album[]>([])
const loading = ref(true)
const failed = ref(false)
const query = ref(library.state.query)
const category = ref(library.state.category)
const sort = ref(library.state.sort)
const visibility = ref(library.state.visibility)
const featuredCover = ref('')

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

// 默认浏览、按最近更新排序、无搜索筛选、至少三本可见且首本有真实封面时使用主封面版式。
const filtersActive = computed(() =>
  !!query.value.trim() || !!category.value || !!visibility.value || sort.value !== 'updated')
const featuredCandidate = computed(() =>
  !props.mine && !filtersActive.value && filtered.value.length >= 3 ? filtered.value[0] : undefined)
const featured = computed(() =>
  featuredCandidate.value && featuredCover.value
    ? { album: featuredCandidate.value, cover: featuredCover.value }
    : undefined)
// 主封面不与其余等宽网格重复：有主封面时网格从第二本开始。
const gridAlbums = computed(() =>
  featured.value ? filtered.value.slice(1) : filtered.value)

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

async function loadFeaturedCover() {
  featuredCover.value = ''
  const candidate = featuredCandidate.value
  if (!candidate) return
  try {
    const { items } = await api.get<{ items: Photo[] }>(`/api/albums/${candidate.id}/photos`)
    if (featuredCandidate.value?.id === candidate.id && items[0]) {
      featuredCover.value = `/api/photos/${items[0].id}/original`
    }
  } catch {
    // 保持网格版式，直到取得当前精选相册的封面。
  }
}

function resetFilters() {
  query.value = ''
  category.value = ''
  visibility.value = ''
}

function persist() {
  library.state.query = query.value
  library.state.category = category.value
  library.state.sort = sort.value
  library.state.visibility = visibility.value
}

function onScroll() {
  library.state.scrollY = window.scrollY
}

watch([featuredCandidate, () => featuredCandidate.value?.id], () => void loadFeaturedCover())
watch([query, category, sort, visibility], persist)

onMounted(() => {
  void loadAlbums().then(() => library.restore())
  window.addEventListener('scroll', onScroll, { passive: true })
})
onBeforeUnmount(() => {
  persist()
  onScroll()
  window.removeEventListener('scroll', onScroll)
})
</script>

<template>
  <div class="page-top">
    <div class="page-title-row">
      <h1 id="album-collection">{{ mine ? '我的相册' : '相册列表' }}</h1>
      <span v-if="!loading && !failed" class="count-chip" aria-live="polite">
        {{ filtered.length }} 本相册<template v-if="filtersActive">（筛选结果）</template>
      </span>
    </div>
    <RouterLink v-if="!mine && session.user?.role === 'member'" :to="{ name: 'album-new' }" class="btn">
      <AppIcon name="plus" />创建相册
    </RouterLink>
  </div>

  <section class="library-section" aria-labelledby="album-collection">
    <div v-if="albums.length || mine" class="filter-bar">
      <label class="search-control">
        <AppIcon name="search" />
        <input v-model="query" type="search" aria-label="搜索相册名称" placeholder="搜索相册名称" />
      </label>
      <div class="filter-controls">
        <label class="select-control" :class="{ 'is-selected': category }">
          <select v-model="category" aria-label="筛选类别">
            <option value="">全部类别</option>
            <option v-for="name in categories" :key="name" :value="name">{{ name }}</option>
          </select>
          <AppIcon name="down" />
        </label>
        <label v-if="mine" class="select-control" :class="{ 'is-selected': visibility }">
          <select v-model="visibility" aria-label="按公开状态筛选">
            <option value="">公开状态</option>
            <option value="public">公开</option>
            <option value="private">私有</option>
          </select>
          <AppIcon name="down" />
        </label>
        <label class="select-control" :class="{ 'is-selected': sort !== 'updated' }">
          <AppIcon name="sort" />
          <select v-model="sort" aria-label="相册排序">
            <option value="updated">最近更新</option>
            <option value="name">按名称</option>
          </select>
          <AppIcon name="down" />
        </label>
      </div>
    </div>

    <div v-if="loading" class="empty" role="status"><span class="spinner"></span>正在加载相册</div>
    <div v-else-if="failed" class="empty" role="alert">
      <AppIcon name="alert" /><strong>相册加载失败</strong>
      <button type="button" class="btn btn-ghost" @click="loadAlbums">重新加载</button>
    </div>
    <div v-else-if="!filtered.length" class="empty">
      <AppIcon name="albums" />
      <strong>{{ albums.length ? '没有匹配的相册' : mine ? '还没有相册' : '暂无相册' }}</strong>
      <button v-if="albums.length" type="button" class="btn btn-ghost" @click="resetFilters">清除筛选</button>
      <RouterLink v-else-if="mine" class="btn" :to="{ name: 'album-new' }"><AppIcon name="plus" />创建相册</RouterLink>
    </div>
    <template v-else>
      <RouterLink
        v-if="featured"
        class="featured-cover"
        :to="{ name: 'album-detail', params: { id: featured.album.id } }"
        @focusin="library.rememberFocus(featured.album.id)"
      >
        <div class="featured-spine">
          <p class="featured-meta">{{ featured.album.category.name }} · {{ featured.album.visibility === 'private' ? '私有' : '公开' }}</p>
          <h2>{{ featured.album.name }}</h2>
          <time :datetime="featured.album.updated_at">最近更新 {{ new Date(featured.album.updated_at).toLocaleDateString('zh-CN') }}</time>
          <span class="featured-action">查看相册 <AppIcon name="arrow" /></span>
        </div>
        <div class="featured-photo">
          <img :src="featured.cover" alt="" @error="featuredCover = ''" />
        </div>
      </RouterLink>
      <div class="album-grid">
        <AlbumCard v-for="album in gridAlbums" :key="album.id" :album="album"
          :track-focus="mine ? 'mine' : 'browse'" />
      </div>
    </template>
  </section>
</template>
