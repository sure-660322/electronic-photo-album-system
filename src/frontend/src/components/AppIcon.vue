<script setup lang="ts">
defineProps<{ name: string }>()

const paths: Record<string, string> = {
  aperture: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM9 3.5l5.6 9.7M19 6l-5.6 9.7M21 13H9.8M15 20.5l-5.6-9.7M5 18l5.6-9.7M3 11h11.2',
  compass: 'M21 12a9 9 0 1 0-18 0 9 9 0 0 0 18 0ZM15.5 8.5l-2 5-5 2 2-5 5-2Z',
  albums: 'M9 3h11a1 1 0 0 1 1 1v11M6 6h11a1 1 0 0 1 1 1v11M4 9h10a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V10a1 1 0 0 1 1-1Zm-1 9 4-4 2 2 2-2 4 4',
  image: 'M5 4h14a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1Zm-1 13 5-5 3 3 2-2 6 6m-5-11h.01',
  plus: 'M12 5v14M5 12h14',
  search: 'M16 10.5a5.5 5.5 0 1 0-11 0 5.5 5.5 0 0 0 11 0Zm-1.5 4 4 4',
  globe: 'M21 12a9 9 0 1 0-18 0 9 9 0 0 0 18 0ZM3 12h18M12 3a15 15 0 0 1 0 18 15 15 0 0 1 0-18Z',
  lock: 'M7 10V7a5 5 0 0 1 10 0v3M6 10h12a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1Zm6 5v2',
  logout: 'M10 4H5v16h5m4-12 4 4-4 4m4-4H9',
  arrow: 'M5 12h14m-5-5 5 5-5 5',
  back: 'M19 12H5m5-5-5 5 5 5',
  upload: 'M12 16V4m-4 4 4-4 4 4M4 15v5h16v-5',
  edit: 'm5 16-1 4 4-1L20 7l-3-3L5 16Zm10-10 3 3',
  left: 'm14 6-6 6 6 6',
  right: 'm10 6 6 6-6 6',
  down: 'm6 9 6 6 6-6',
  close: 'm6 6 12 12M18 6 6 18',
  eye: 'M2 12s3.6-6 10-6 10 6 10 6-3.6 6-10 6-10-6-10-6Zm13 0a3 3 0 1 0-6 0 3 3 0 0 0 6 0Z',
  eyeOff: 'm3 3 18 18M10.5 6.1A13 13 0 0 1 12 6c6.4 0 10 6 10 6a15 15 0 0 1-4 4M6.1 7.9C3.5 9.6 2 12 2 12s3.6 6 10 6a10.5 10.5 0 0 0 3.1-.5',
  sort: 'M8 18V6m-3 3 3-3 3 3m5-3v12m-3-3 3 3 3-3',
  expand: 'M9 4H4v5m11-5h5v5m0 6v5h-5m-6 0H4v-5',
  check: 'm5 12 4 4L19 6',
  alert: 'M21 12a9 9 0 1 0-18 0 9 9 0 0 0 18 0Zm-9-4v5m0 3h.01',
  thumbsUp: 'M9 21V10.5l3.7-6.6a1.7 1.7 0 0 1 3.2 1.1L15 10h4.8a2 2 0 0 1 1.95 2.44l-1.6 7A2 2 0 0 1 18.2 21H9ZM3 11h3v10H3a1 1 0 0 1-1-1v-8a1 1 0 0 1 1-1Z',
  tag: 'M3 11V4h7l11 11-7 7L3 11Zm4.5-2.5h.01',
  trash: 'M4 7h16M10 4h4m-8 3 1 13h10l1-13M10 11v6m4-6v6',
}
</script>

<template>
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75"
    stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" class="icon">
    <path :d="paths[name]" />
  </svg>
</template>
