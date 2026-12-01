import { createRouter, createWebHistory } from 'vue-router'

import { useSession } from '@/stores/session'

const router = createRouter({
  history: createWebHistory(),
  scrollBehavior: () => ({ top: 0 }),
  routes: [
    { path: '/', redirect: { name: 'albums' } },
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
      meta: { public: true },
    },
    {
      path: '/register',
      name: 'register',
      component: () => import('@/views/RegisterView.vue'),
      meta: { public: true },
    },
    {
      path: '/albums',
      name: 'albums',
      component: () => import('@/views/AlbumsView.vue'),
    },
    {
      path: '/albums/mine',
      name: 'my-albums',
      meta: { member: true },
      component: () => import('@/views/MyAlbumsView.vue'),
    },
    {
      path: '/categories',
      name: 'categories',
      meta: { admin: true },
      component: () => import('@/views/CategoriesView.vue'),
    },
    {
      path: '/albums/new',
      name: 'album-new',
      meta: { member: true },
      component: () => import('@/views/AlbumFormView.vue'),
    },
    {
      path: '/albums/:id(\\d+)',
      name: 'album-detail',
      component: () => import('@/views/AlbumDetailView.vue'),
    },
    {
      path: '/albums/:id(\\d+)/edit',
      name: 'album-edit',
      meta: { member: true },
      component: () => import('@/views/AlbumFormView.vue'),
    },
    {
      path: '/photos/:id(\\d+)',
      name: 'photo-detail',
      component: () => import('@/views/PhotoDetailView.vue'),
    },
    { path: '/:pathMatch(.*)*', redirect: { name: 'albums' } },
  ],
})

router.beforeEach(async (to) => {
  const { state, load } = useSession()
  if (to.meta.public) {
    return true
  }
  await load()
  if (!state.user) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.member && state.user.role !== 'member') return { name: 'albums' }
  if (to.meta.admin && state.user.role !== 'admin') return { name: 'albums' }
  return true
})

export default router
