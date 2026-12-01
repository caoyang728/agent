<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useWorkspaceStore } from '../stores/workspace'

defineProps<{ open: boolean }>()
const emit = defineEmits<{ close: [] }>()

const store = useWorkspaceStore()
const preRef = ref<HTMLElement | null>(null)
const follow = ref(true)

const code = computed(() => (store.streaming ? store.streamingCode : store.viewingHtml))
const charCount = computed(() => code.value.length)

function onScroll() {
  const el = preRef.value
  if (!el) return
  follow.value = el.scrollHeight - el.scrollTop - el.clientHeight < 80
}

watch(
  () => store.streamingCode.length,
  () => {
    if (!follow.value) return
    nextTick(() => {
      const el = preRef.value
      if (el) el.scrollTop = el.scrollHeight
    })
  }
)

async function copy() {
  try {
    await navigator.clipboard.writeText(code.value)
    store.notify('已复制完整 HTML')
  } catch {
    store.notify('复制失败，请手动选择')
  }
}
</script>

<template>
  <aside
    v-if="open"
    class="absolute inset-y-0 right-0 z-20 flex w-full max-w-[560px] flex-col border-l border-slate-200 bg-slate-900 text-slate-100 shadow-2xl"
  >
    <header class="flex h-12 shrink-0 items-center justify-between border-b border-white/10 px-4">
      <div class="flex items-center gap-2 text-xs">
        <span class="font-semibold">index.html</span>
        <span class="text-slate-400">{{ charCount }} 字符</span>
        <span v-if="store.streaming" class="rounded bg-amber-500/20 px-1.5 py-0.5 text-[10px] text-amber-300">
          实时写入
        </span>
      </div>
      <div class="flex items-center gap-3 text-[11px] text-slate-300">
        <button class="hover:text-white" @click="copy">复制</button>
        <button class="hover:text-white" @click="emit('close')">关闭</button>
      </div>
    </header>
    <pre
      ref="preRef"
      class="flex-1 overflow-auto whitespace-pre-wrap break-words px-4 py-3 font-mono text-[11px] leading-relaxed text-slate-200"
      @scroll="onScroll"
      >{{ code || '/* 生成开始后会实时显示代码 */' }}</pre
    >
  </aside>
</template>
