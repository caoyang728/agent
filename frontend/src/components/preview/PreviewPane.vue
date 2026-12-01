<script setup lang="ts">
import { computed, ref } from 'vue'
import { useWorkspaceStore } from '../../stores/workspace'

defineProps<{ codeOpen: boolean }>()
const emit = defineEmits<{ 'toggle-code': [] }>()

const store = useWorkspaceStore()
const device = ref<'desktop' | 'mobile'>('desktop')
const frameKey = ref(0)
const stageRef = ref<HTMLElement | null>(null)

const html = computed(() => store.viewingHtml)
const emptyDoc = `<!DOCTYPE html><html><body style="margin:0;display:flex;align-items:center;justify-content:center;height:100vh;font-family:-apple-system,sans-serif;color:#94a3b8;font-size:13px">还没有可预览的内容</body></html>`

function refresh() {
  frameKey.value += 1
}

async function toggleFullscreen() {
  const el = stageRef.value
  if (!el) return
  if (document.fullscreenElement) {
    await document.exitFullscreen()
  } else {
    await el.requestFullscreen?.()
  }
}
</script>

<template>
  <section class="flex h-full min-h-0 flex-1 flex-col bg-slate-100">
    <header class="flex h-12 shrink-0 items-center justify-between gap-3 border-b border-slate-200 bg-white px-4">
      <div class="flex min-w-0 items-center gap-2">
        <div class="flex rounded-lg border border-slate-200 p-0.5">
          <button
            class="rounded-md px-2.5 py-1 text-xs transition"
            :class="device === 'desktop' ? 'bg-slate-900 text-white' : 'text-slate-500 hover:text-slate-800'"
            @click="device = 'desktop'"
          >
            桌面
          </button>
          <button
            class="rounded-md px-2.5 py-1 text-xs transition"
            :class="device === 'mobile' ? 'bg-slate-900 text-white' : 'text-slate-500 hover:text-slate-800'"
            @click="device = 'mobile'"
          >
            移动
          </button>
        </div>
        <span class="truncate text-xs text-slate-500">
          {{ store.viewingVersion?.label || '暂无版本' }}
          <span v-if="store.isViewingHistory" class="ml-1 rounded bg-amber-50 px-1.5 py-0.5 text-[10px] text-amber-600">
            历史版本
          </span>
        </span>
      </div>

      <div class="flex shrink-0 items-center gap-2 text-xs">
        <button
          class="rounded-lg border px-2.5 py-1 transition"
          :class="codeOpen ? 'border-brand-500 text-brand-600' : 'border-slate-200 text-slate-500 hover:text-slate-800'"
          @click="emit('toggle-code')"
        >
          代码
        </button>
        <button class="rounded-lg border border-slate-200 px-2.5 py-1 text-slate-500 hover:text-slate-800" @click="refresh">
          刷新
        </button>
        <button
          class="rounded-lg border border-slate-200 px-2.5 py-1 text-slate-500 hover:text-slate-800"
          @click="toggleFullscreen"
        >
          全屏
        </button>
      </div>
    </header>

    <div class="relative min-h-0 flex-1 overflow-hidden p-4">
      <div
        v-if="store.streaming"
        class="absolute left-1/2 top-6 z-10 -translate-x-1/2 rounded-full bg-slate-900/85 px-3.5 py-1.5 text-xs text-white shadow-lg"
      >
        正在生成 · {{ store.elapsed }}s
        <span v-if="store.queuePosition" class="ml-1 text-slate-300">（排队中，前面还有 {{ store.queuePosition }} 个）</span>
      </div>

      <div
        ref="stageRef"
        class="mx-auto flex h-full justify-center overflow-hidden bg-white shadow-sm transition-all"
        :class="device === 'mobile' ? 'w-[375px] rounded-3xl border-4 border-slate-800' : 'w-full rounded-xl border border-slate-200'"
      >
        <iframe
          :key="`${frameKey}:${store.viewingVersionId || 'empty'}`"
          :srcdoc="html || emptyDoc"
          sandbox="allow-scripts allow-forms allow-modals"
          class="h-full w-full border-0 bg-white"
          title="应用预览"
        ></iframe>
      </div>
    </div>
  </section>
</template>
