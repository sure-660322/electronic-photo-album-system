<script setup lang="ts">
import AppIcon from '@/components/AppIcon.vue'
</script>

<template>
  <div class="auth-layout surface">
    <div class="auth-art" aria-hidden="true"></div>
    <section class="auth-panel" aria-labelledby="auth-title">
      <RouterLink :to="{ name: 'login' }" class="brand auth-brand">
        <span class="brand-icon"><AppIcon name="aperture" /></span>
        <span>光屿相册</span>
      </RouterLink>
      <slot />
    </section>
  </div>
</template>
