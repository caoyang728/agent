<script setup lang="ts">
import { computed, ref } from 'vue'
import { errorText } from '../../api/client'
import { useWorkspaceStore } from '../../stores/workspace'
import type { ChatMessage } from '../../api/types'
import StepList from './StepList.vue'

const props = defineProps<{ message: ChatMessage }>()
const store = useWorkspaceStore()
const showDetail = ref(false)

const isUser = computed(() => props.message.role === 'user')
const isSystem = computed(() => props.message.role === 'system')
const version = computed(() =>
  store.versions.find((item) => item.id === props.message.meta.version_id) || null
)
const previousVersion = computed(() => {
  const seq = props.message.meta.version_seq
  if (!seq || seq <= 1) return null
  return store.versions.find((item) => item.seq === seq - 1) || null
})
const hasError = computed(() => !!props.message.meta.error)
const errorCode = computed(() => props.message.meta.error?.code || '')

async function copy() {
  try {
    await navigator.clipboard.writeText(props.message.content)
    store.notify('已复制消息内容')
  } catch {
    store.notify('复制失败，请手动选择文本')
  }
}

async function rollbackBefore() {
  if (!previousVersion.value) {
    store.notify('这是第一个版本，没有可回滚的上一版')
    return
  }
  if (!window.confirm(`回滚到 ${previousVersion.value.label}？会生成一个新版本，历史版本不会被删除。`)) return
  await store.rollback(previousVersion.value.id)
}
</script>

<template>
  <div v-if="isSystem" class="flex justify-center py-1">
    <div class="rounded-full border border-slate-200 bg-white px-3 py-1 text-[11px] text-slate-500">
      {{ message.content }}
    </div>
  </div>

  <div v-else class="flex flex-col gap-1.5" :class="isUser ? 'items-end' : 'items-start'">
    <div
      v-if="isUser"
      class="max-w-[85%] whitespace-pre-wrap break-words rounded-2xl rounded-br-md bg-slate-900 px-4 py-2.5 text-sm text-white"
    >
      {{ message.content }}
    </div>

    <div v-else class="w-full max-w-[92%] rounded-2xl rounded-bl-md border border-slate-200 bg-white px-4 py-3">
      <div class="mb-2 flex items-center gap-2">
        <span class="inline-block h-2 w-2 rounded-full bg-brand-600"></span>
        <span class="text-xs font-semibold text-slate-700">AtomLite</span>
        <span
          v-if="message.status === 'running'"
          class="rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-medium text-amber-600"
        >
          生成中
        </span>
        <span
          v-else-if="message.status === 'failed'"
          class="rounded-full bg-red-50 px-2 py-0.5 text-[10px] font-medium text-red-500"
        >
          失败
        </span>
        <span
          v-else-if="message.status === 'canceled'"
          class="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-500"
        >
          已中断
        </span>
        <span v-else-if="version" class="rounded-full bg-brand-50 px-2 py-0.5 text-[10px] font-medium text-brand-700">
          {{ version.label }}
        </span>
      </div>

      <StepList v-if="message.meta.steps && message.meta.steps.length" :steps="message.meta.steps" class="mb-2" />

      <p v-if="message.content" class="whitespace-pre-wrap break-words text-sm text-slate-700">
        {{ message.content }}
      </p>

      <div v-if="hasError" class="mt-2 rounded-lg bg-red-50 px-3 py-2 text-xs text-red-600">
        <div class="flex items-center justify-between gap-2">
          <span>{{ errorText(errorCode, message.meta.error?.message || '生成失败') }}</span>
          <button class="shrink-0 font-medium underline" @click="showDetail = !showDetail">
            {{ showDetail ? '收起详情' : '查看详情' }}
          </button>
        </div>
        <div v-if="showDetail" class="mt-2 space-y-0.5 font-mono text-[11px] text-red-500/90">
          <div>code: {{ errorCode }}</div>
          <div>model: {{ message.meta.error?.model || '-' }}</div>
          <div>duration: {{ message.meta.error?.duration_ms ?? '-' }}ms</div>
          <div class="break-all">message: {{ message.meta.error?.message }}</div>
        </div>
      </div>

      <div v-if="message.status !== 'running'" class="mt-2.5 flex flex-wrap items-center gap-3 text-[11px] text-slate-400">
        <button class="hover:text-brand-600" @click="copy">复制</button>
        <button
          v-if="!store.readonly"
          class="hover:text-brand-600"
          @click="store.regenerate(message)"
        >
          重新生成
        </button>
        <button v-if="!store.readonly" class="hover:text-brand-600" @click="rollbackBefore">回滚到此之前</button>
        <button
          class="hover:text-brand-600"
          :class="message.meta.feedback === 'up' ? 'text-brand-600' : ''"
          @click="store.feedback(message, 'up')"
        >
          👍
        </button>
        <button
          class="hover:text-red-500"
          :class="message.meta.feedback === 'down' ? 'text-red-500' : ''"
          @click="store.feedback(message, 'down')"
        >
          👎
        </button>
        <span v-if="message.meta.duration_ms" class="ml-auto">
          耗时 {{ (message.meta.duration_ms / 1000).toFixed(1) }}s
        </span>
      </div>
    </div>
  </div>
</template>
