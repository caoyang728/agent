<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api, ApiError } from '../api/client'
import type { VersionDetail } from '../api/types'

const props = defineProps<{ token: string }>()

const data = ref<{ project: { id: string; title: string }; version: VersionDetail } | null>(null)
const error = ref('')
const loading = ref(true)

onMounted(async () => {
  try {
    data.value = await api.get(`/share/${props.token}`)
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '分享内容加载失败'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="flex h-full flex-col bg-slate-100">
    <header class="flex h-14 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-5">
      <div class="flex min-w-0 items-center gap-3">
        <span class="inline-block h-3 w-3 rounded bg-brand-600"></span>
        <span class="truncate text-sm font-semibold text-slate-900">{{ data?.project.title || 'AtomLite 分享' }}</span>
        <span v-if="data" class="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] text-slate-500">
          {{ data.version.label }}
        </span>
      </div>
      <div class="flex items-center gap-3 text-xs text-slate-400">
        <span>只读分享</span>
        <a href="/" class="text-brand-600 hover:underline">我也要做一个 →</a>
      </div>
    </header>

    <main class="flex min-h-0 flex-1 items-center justify-center p-4">
      <div v-if="loading" class="text-sm text-slate-400">加载中…</div>
      <div v-else-if="error" class="text-center">
        <p class="text-sm text-slate-500">{{ error }}</p>
        <a href="/" class="mt-3 inline-block rounded-lg bg-slate-900 px-4 py-2 text-xs text-white">回到首页</a>
      </div>
      <iframe
        v-else
        :srcdoc="data?.version.code_html || ''"
        sandbox="allow-scripts allow-forms allow-modals"
        class="h-full w-full rounded-xl border border-slate-200 bg-white shadow-sm"
        title="分享的应用"
      ></iframe>
    </main>
  </div>
</template>
