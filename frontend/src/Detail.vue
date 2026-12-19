<script setup>
import { label, show } from './ui';
defineProps({ row: Object, data: Object });
</script>
<template>
  <dl class="details">
    <template v-for="(v, k) in row" :key="k">
      <div v-if="v != null && !['isRead', 'link'].includes(k)">
        <dt>{{ label(k) }}</dt>
        <dd>{{ show(k, v, data) }}</dd>
      </div>
    </template>
  </dl>
</template>
