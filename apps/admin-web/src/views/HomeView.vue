<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const { name } = storeToRefs(store)
</script>

<template>
  <section class="home-view">
    <el-card>
      <template #header>
        <span>{{ name }}</span>
      </template>
      <p>Vue 3 + Vite + Element Plus baseline initialized in Batch C.</p>
      <el-button type="primary">
        Batch C ready
      </el-button>
    </el-card>
  </section>
</template>

<style scoped>
.home-view {
  max-width: 48rem;
  margin: 4rem auto;
  padding: 0 1.5rem;
}
</style>
