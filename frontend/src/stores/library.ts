// 相册列表页的筛选、滚动与焦点状态：从相册详情逐级返回时还原。
import { reactive } from 'vue'

interface LibraryState {
  query: string
  category: string
  sort: string
  visibility: string
  scrollY: number
  focusedAlbumId: number | null
}

const browse = reactive<LibraryState>({
  query: '', category: '', sort: 'updated', visibility: '', scrollY: 0, focusedAlbumId: null,
})
const mine = reactive<LibraryState>({
  query: '', category: '', sort: 'updated', visibility: '', scrollY: 0, focusedAlbumId: null,
})

export function useLibraryState(scope: 'browse' | 'mine') {
  const state = scope === 'mine' ? mine : browse

  function rememberFocus(albumId: number) {
    state.focusedAlbumId = albumId
    state.scrollY = window.scrollY
  }

  function restore(): { scrolled: boolean } {
    const scrolled = state.scrollY > 0
    if (scrolled) window.scrollTo({ top: state.scrollY })
    if (state.focusedAlbumId !== null) {
      // 还原键盘焦点到离开前所选中的相册卡片。
      requestAnimationFrame(() => {
        const card = document.querySelector<HTMLElement>(
          `[data-album-id="${state.focusedAlbumId}"]`,
        )
        card?.focus()
      })
    }
    return { scrolled }
  }

  function reset() {
    state.query = ''
    state.category = ''
    state.sort = 'updated'
    state.visibility = ''
    state.scrollY = 0
    state.focusedAlbumId = null
  }

  return { state, rememberFocus, restore, reset }
}
