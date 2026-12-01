import { createApp } from 'vue'

import App from './App.vue'
import { onSessionExpired } from './api/client'
import router from './router'
import { useSession } from './stores/session'
import './assets/style.css'

const { state, clear } = useSession()
onSessionExpired(() => {
  const route = router.currentRoute.value
  if (!state.user || route.meta.public) return
  clear()
  void router.replace({ name: 'login', query: { redirect: route.fullPath, expired: '1' } })
})

createApp(App).use(router).mount('#app')
