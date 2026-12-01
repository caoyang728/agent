<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useWorkspaceStore } from '../../stores/workspace'

const emit = defineEmits<{ diff: [] }>()

const store = useWorkspaceStore()
const router = useRouter()
const busy = ref(false)

const ordered = computed(() => [...store.versions].sort((a, b) => a.seq - b.seq))
const sourceText: Record<string, string> = {
  initial: '初版',
  edit: '对话修改',
  rollback: '回滚',
  remix: 'Remix',
}

function formatTime(value: string) {
  const date = new Date(value)
  return `${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
}

async function rollback() {
  const target = store.viewingVersion
  if (!target) return
  if (!window.confirm(`回滚到 ${target.label}？会生成一个新版本，历史版本不会丢失。`)) return
  busy.value = true
  try {
    await store.rollback(target.id)
  } finally {
    busy.value = false
  }
}

async function share() {
  const target = store.viewingVersion
  if (!target) return
  busy.value = true
  try {
    await store.share(target.id)
  } catch {
    store.notify('生成分享链接失败')
  } finally {
    busy.value = false
  }
}

async function exportHtml() {
  const target = store.viewingVersion
  if (!target) return
  await store.exportHtml(target.id)
}

async function remix() {
  const target = store.viewingVersion
  if (!target) return
  busy.value = true
  try {
    const id = await store.remix(target.id)
    if (id) router.push({ name: 'workspace', params: { id } })
  } finally {
    busy.value = false
  }
}

async function removeVersion() {
  const target = store.viewingVersion
  if (!target) return
  if (target.id === store.currentVersionId) {
    store.notify('当前版本不能删除，请先切到其他版本')
    return
  }
  if (!window.confirm(`删除 ${target.label}？该版本内容不可恢复。`)) return
  busy.value = true
  try {
    await store.removeVersion(target.id)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="shrink-0 border-t border-slate-200 bg-white">
    <div class="flex h-9 items-center justify-between px-4">
      <div class="flex items-center gap-2 text-xs font-semibold text-slate-700">
        版本
        <span class="font-normal text-slate-400">{{ store.versions.length }} 个</span>
        <button
          v-if="store.isViewingHistory && !store.readonly"
          class="rounded bg-brand-50 px-2 py-0.5 text-[11px] font-medium text-brand-700"
          @click="store.reselectCurrent()"
        >
          回到最新
        </button>
      </div>
      <div v-if="store.viewingVersion" class="flex items-center gap-3 text-[11px] text-slate-500">
        <button class="hover:text-brand-600 disabled:opacity-40" :disabled="busy || store.readonly" @click="rollback">
          回滚到此版本
        </button>
        <button class="hover:text-brand-600 disabled:opacity-40" :disabled="busy" @click="share">分享链接</button>
        <button class="hover:text-brand-600" @click="exportHtml">导出 HTML</button>
        <button
          v-if="store.versions.length > 1"
          class="hover:text-brand-600"
          @click="emit('diff')"
        >
          版本对比
        </button>
        <button class="hover:text-brand-600 disabled:opacity-40" :disabled="busy" @click="remix">Remix</button>
        <button
          class="hover:text-red-500 disabled:opacity-30"
          :disabled="busy || store.readonly || store.viewingVersion.id === store.currentVersionId"
          @click="removeVersion"
        >
          删除
        </button>
      </div>
    </div>

    <div class="flex gap-2 overflow-x-auto px-4 pb-3">
      <div v-if="!ordered.length" class="py-3 text-xs text-slate-400">还没有版本，生成完成后会自动出现</div>
      <button
        v-for="item in ordered"
        :key="item.id"
        class="min-w-[150px] shrink-0 rounded-xl border px-3 py-2 text-left transition"
        :class="
          store.viewingVersionId === item.id
            ? 'border-brand-500 bg-brand-50/60'
            : 'border-slate-200 bg-white hover:border-slate-300'
        "
        @click="store.selectVersion(item.id)"
      >
        <div class="truncate text-xs font-semibold text-slate-800">{{ item.label }}</div>
        <div class="mt-0.5 flex items-center gap-1.5 text-[10px] text-slate-400">
          <span class="rounded bg-slate-100 px-1.5 py-0.5 text-slate-500">{{ sourceText[item.source] || item.source }}</span>
          <span>{{ formatTime(item.created_at) }}</span>
          <span>{{ Math.round(item.size / 1024) }}KB</span>
        </div>
      </button>
    </div>
  </section>
</template>
