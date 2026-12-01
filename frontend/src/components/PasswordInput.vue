<script setup lang="ts">
import { ref } from 'vue'

import AppIcon from '@/components/AppIcon.vue'

defineProps<{ id: string; autocomplete: string; invalid?: boolean; describedBy?: string }>()
const model = defineModel<string>({ required: true })
const visible = ref(false)
</script>

<template>
  <div class="password-control">
    <input :id="id" v-model="model" :type="visible ? 'text' : 'password'" :autocomplete="autocomplete"
      :aria-invalid="invalid || undefined" :aria-describedby="describedBy" required />
    <button type="button" class="icon-btn" :aria-label="visible ? '隐藏密码' : '显示密码'" @click="visible = !visible">
      <AppIcon :name="visible ? 'eyeOff' : 'eye'" />
    </button>
  </div>
</template>
