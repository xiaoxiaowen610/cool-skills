<script setup>
import { ref, watchEffect } from 'vue';

import { mountLiquidDrop } from './liquid-drop.js';

const props = defineProps({
  radius: { type: Number, default: 90 },
  autoplay: { type: Boolean, default: true }
});
const host = ref(null);
watchEffect(onCleanup => {
  if (host.value) onCleanup(mountLiquidDrop(host.value, props));
}, { flush: 'post' });
</script>

<template>
  <div ref="host"><slot /></div>
</template>
