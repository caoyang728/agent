<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import ChatPanel from '../components/chat/ChatPanel.vue'
import CodeDrawer from '../components/CodeDrawer.vue'
import PreviewPane from '../components/preview/PreviewPane.vue'
import DiffDialog from '../components/versions/DiffDialog.vue'
import VersionStrip from '../components/versions/VersionStrip.vue'
import { useSessionStore } from '../stores/session'
import { useWorkspaceStore } from '../stores/workspace'

const props = defineProps<{ id: string }>()
const router = useRouter()
const store = useWorkspaceStore()
const session = useSessionStore()

const codeOpen = ref(false)
const diffOpen = ref(false)
const mobileTab = ref<'chat' | 'preview' | 'versions'>('preview')
const isNarrow = ref(false)
const tabs = [
  { key: 'chat', label: '对话' },
  { key: 'preview', label: '预览' },
  { key: 'versions', label: '版本' },
] as const

const title = computed(() => store.project?.title || '加载中…')

let media: MediaQueryList | null = null
function onMediaChange(event: MediaQueryListEvent | MediaQueryList) {
  isNarrow.value = event.matches
}

onMounted(() => {
  media = window.matchMedia('(max-width: 900px)')
  onMediaChange(media)
  media.addEventListener('change', onMediaChange)
})

onBeforeUnmount(() => {
  media?.removeEventListener('change', onMediaChange)
  store.dispose()
})

watch(
  () => props.id,
  (id) => {
    if (id) void store.load(id)
  },
  { immediate: true }
)

async function renameProject() {
  if (!store.project || store.readonly) return
  const value = window.prompt('重命名项目', store.project.title)
  if (!value || !value.trim()) return
  await session.rename(store.project.id, value.trim())
  store.project.title = value.trim()
}

async function shareCurrent() {
  if (!store.viewingVersion) return
  try {
    await store.share(store.viewingVersion.id)
  } catch {
    store.notify('生成分享链接失败')
  }
}

async function exportCurrent() {
  if (!store.viewingVersion) return
  await store.exportHtml(store.viewingVersion.id)
}
</script>

<template>
  <div class="flex h-full flex-col">
    <header class="flex h-14 shrink-0 items-center justify-between gap-4 border-b border-slate-200 bg-white px-4">
      <div class="flex min-w-0 items-center gap-3">
        <button
          class="rounded-lg border border-slate-200 px-2.5 py-1 text-xs text-slate-500 hover:text-slate-800"
          @click="router.push({ name: 'home' })"
        >
          ← 返回
        </button>
        <button class="min-w-0 truncate text-sm font-semibold text-slate-900 hover:text-brand-600" @click="renameProject">
          {{ title }}
        </button>
        <span v-if="store.readonly" class="rounded-full bg-amber-50 px-2 py-0.5 text-[10px] text-amber-600">示例 · 只读</span>
        <span v-if="store.currentVersionId" class="hidden text-xs text-slate-400 sm:inline">
          当前 {{ store.versions.find((v) => v.id === store.currentVersionId)?.label || '' }}
        </span>
      </div>

      <div class="flex shrink-0 items-center gap-2 text-xs">
        <button
          class="rounded-lg border border-slate-200 px-3 py-1.5 text-slate-600 hover:border-brand-500 hover:text-brand-600"
          @click="shareCurrent"
        >
          分享
        </button>
        <button
          class="rounded-lg bg-slate-900 px-3 py-1.5 font-medium text-white hover:bg-slate-800"
          @click="exportCurrent"
        >
          导出 HTML
        </button>
      </div>
    </header>

    <div v-if="isNarrow" class="flex shrink-0 border-b border-slate-200 bg-white text-xs">
      <button
        v-for="tab in tabs"
        :key="tab.key"
        class="flex-1 py-2 font-medium transition"
        :class="mobileTab === tab.key ? 'border-b-2 border-brand-600 text-brand-700' : 'text-slate-500'"
        @click="mobileTab = tab.key"
      >
        {{ tab.label }}
      </button>
    </div>

    <div v-if="store.loadError" class="flex flex-1 items-center justify-center">
      <div class="text-center">
        <p class="text-sm text-slate-500">{{ store.loadError }}</p>
        <button class="mt-3 rounded-lg bg-slate-900 px-4 py-2 text-xs text-white" @click="router.push({ name: 'home' })">
          回到首页
        </button>
      </div>
    </div>

    <div v-else-if="store.loading && !store.project" class="flex min-h-0 flex-1">
      <div class="w-[400px] shrink-0 space-y-3 border-r border-slate-200 bg-white p-4">
        <div class="h-4 w-24 animate-pulse rounded bg-slate-100"></div>
        <div class="h-16 w-full animate-pulse rounded-xl bg-slate-100"></div>
        <div class="h-24 w-3/4 animate-pulse rounded-xl bg-slate-100"></div>
        <div class="h-16 w-full animate-pulse rounded-xl bg-slate-100"></div>
      </div>
      <div class="flex-1 p-4">
        <div class="h-full w-full animate-pulse rounded-xl bg-white"></div>
      </div>
    </div>

    <main v-else class="relative flex min-h-0 flex-1">
      <div
        v-show="!isNarrow || mobileTab === 'chat'"
        class="flex min-h-0 shrink-0 border-r border-slate-200"
        :class="isNarrow ? 'w-full' : 'w-[400px]'"
      >
        <ChatPanel class="w-full" />
      </div>
      <div v-show="!isNarrow || mobileTab === 'preview'" class="relative flex min-w-0 flex-1">
        <PreviewPane :code-open="codeOpen" @toggle-code="codeOpen = !codeOpen" />
        <CodeDrawer :open="codeOpen" @close="codeOpen = false" />
      </div>
    </main>

    <div v-show="!isNarrow || mobileTab === 'versions'">
      <VersionStrip @diff="diffOpen = true" />
    </div>

    <DiffDialog :open="diffOpen" @close="diffOpen = false" />

    <transition name="fade">
      <div
        v-if="store.notice"
        class="pointer-events-none fixed bottom-6 left-1/2 z-50 -translate-x-1/2 rounded-xl bg-slate-900/90 px-4 py-2 text-xs text-white shadow-lg"
      >
        {{ store.notice }}
      </div>
    </transition>
  </div>
</template>

<style scoped>
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
