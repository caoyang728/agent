<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useWorkspaceStore } from '../../stores/workspace'

interface DiffRow {
  type: 'same' | 'add' | 'del'
  text: string
}

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ close: [] }>()

const store = useWorkspaceStore()
const fromId = ref('')
const toId = ref('')
const loading = ref(false)
const rows = ref<DiffRow[]>([])
const showAll = ref(false)

const ordered = computed(() => [...store.versions].sort((a, b) => a.seq - b.seq))
const added = computed(() => rows.value.filter((row) => row.type === 'add').length)
const removed = computed(() => rows.value.filter((row) => row.type === 'del').length)

/** 行级 LCS diff；超大文件退化成逐行比较，避免 O(n*m) 卡住界面 */
function diffLines(before: string, after: string): DiffRow[] {
  const a = before.split('\n')
  const b = after.split('\n')
  const n = a.length
  const m = b.length

  if (n * m > 2_000_000) {
    const output: DiffRow[] = []
    for (let i = 0; i < Math.max(n, m); i += 1) {
      if (a[i] === b[i]) {
        if (a[i] !== undefined) output.push({ type: 'same', text: a[i] })
      } else {
        if (a[i] !== undefined) output.push({ type: 'del', text: a[i] })
        if (b[i] !== undefined) output.push({ type: 'add', text: b[i] })
      }
    }
    return output
  }

  const dp: Uint32Array[] = Array.from({ length: n + 1 }, () => new Uint32Array(m + 1))
  for (let i = n - 1; i >= 0; i -= 1) {
    for (let j = m - 1; j >= 0; j -= 1) {
      dp[i][j] = a[i] === b[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1])
    }
  }

  const output: DiffRow[] = []
  let i = 0
  let j = 0
  while (i < n && j < m) {
    if (a[i] === b[j]) {
      output.push({ type: 'same', text: a[i] })
      i += 1
      j += 1
    } else if (dp[i + 1][j] >= dp[i][j + 1]) {
      output.push({ type: 'del', text: a[i] })
      i += 1
    } else {
      output.push({ type: 'add', text: b[j] })
      j += 1
    }
  }
  while (i < n) {
    output.push({ type: 'del', text: a[i] })
    i += 1
  }
  while (j < m) {
    output.push({ type: 'add', text: b[j] })
    j += 1
  }
  return output
}

/** 连续 8 行以上的相同内容折叠成一行提示 */
const visibleRows = computed(() => {
  if (showAll.value) return rows.value.map((row) => ({ kind: 'line' as const, row }))
  const result: ({ kind: 'line'; row: DiffRow } | { kind: 'gap'; count: number })[] = []
  let index = 0
  while (index < rows.value.length) {
    const row = rows.value[index]
    if (row.type !== 'same') {
      result.push({ kind: 'line', row })
      index += 1
      continue
    }
    let end = index
    while (end < rows.value.length && rows.value[end].type === 'same') end += 1
    const run = end - index
    if (run > 8) {
      result.push({ kind: 'line', row: rows.value[index] })
      result.push({ kind: 'gap', count: run - 2 })
      result.push({ kind: 'line', row: rows.value[end - 1] })
    } else {
      for (let k = index; k < end; k += 1) result.push({ kind: 'line', row: rows.value[k] })
    }
    index = end
  }
  return result
})

async function compute() {
  if (!fromId.value || !toId.value || fromId.value === toId.value) {
    rows.value = []
    return
  }
  loading.value = true
  rows.value = []
  showAll.value = false
  try {
    await store.ensureHtml(fromId.value)
    await store.ensureHtml(toId.value)
    rows.value = diffLines(store.versionHtml(fromId.value), store.versionHtml(toId.value))
  } finally {
    loading.value = false
  }
}

watch(
  () => props.open,
  async (open) => {
    if (!open) return
    const list = ordered.value
    if (!list.length) return
    if (!fromId.value || !list.some((item) => item.id === fromId.value)) fromId.value = list[0].id
    if (!toId.value || !list.some((item) => item.id === toId.value)) toId.value = list[list.length - 1].id
    await compute()
  }
)
</script>

<template>
  <div v-if="open" class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-6">
    <div class="flex h-full max-h-[80vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl">
      <header class="flex shrink-0 items-center justify-between gap-3 border-b border-slate-200 px-5 py-3">
        <div class="flex items-center gap-2 text-sm font-semibold text-slate-800">版本对比</div>
        <div class="flex items-center gap-2 text-xs">
          <select v-model="fromId" class="rounded-lg border border-slate-200 px-2 py-1" @change="compute">
            <option v-for="item in ordered" :key="item.id" :value="item.id">{{ item.label }}</option>
          </select>
          <span class="text-slate-400">→</span>
          <select v-model="toId" class="rounded-lg border border-slate-200 px-2 py-1" @change="compute">
            <option v-for="item in ordered" :key="item.id" :value="item.id">{{ item.label }}</option>
          </select>
          <button class="ml-2 rounded-lg border border-slate-200 px-2 py-1 text-slate-500 hover:text-slate-800" @click="emit('close')">
            关闭
          </button>
        </div>
      </header>

      <div class="flex shrink-0 items-center gap-3 border-b border-slate-100 px-5 py-2 text-[11px]">
        <span class="text-brand-700">+{{ added }} 行新增</span>
        <span class="text-red-500">-{{ removed }} 行删除</span>
        <button class="ml-auto text-slate-400 hover:text-slate-700" @click="showAll = !showAll">
          {{ showAll ? '收起未变行' : '显示全部行' }}
        </button>
      </div>

      <div class="min-h-0 flex-1 overflow-auto bg-slate-50 px-2 py-2 font-mono text-[11px] leading-relaxed">
        <div v-if="loading" class="px-3 py-6 text-center text-slate-400">正在加载版本内容…</div>
        <div v-else-if="!rows.length" class="px-3 py-6 text-center text-slate-400">
          选择两个不同的版本进行对比
        </div>
        <template v-else>
          <template v-for="(item, index) in visibleRows" :key="index">
            <div v-if="item.kind === 'gap'" class="my-1 rounded bg-slate-100 px-3 py-1 text-center text-slate-400">
              ⋯ {{ item.count }} 行未变化
            </div>
            <div
              v-else
              class="whitespace-pre-wrap break-words px-3"
              :class="
                item.row.type === 'add'
                  ? 'bg-emerald-50 text-emerald-800'
                  : item.row.type === 'del'
                    ? 'bg-red-50 text-red-700'
                    : 'text-slate-500'
              "
            >
              <span class="mr-2 inline-block w-3 select-none text-slate-300">
                {{ item.row.type === 'add' ? '+' : item.row.type === 'del' ? '-' : '' }}
              </span>
              {{ item.row.text || ' ' }}
            </div>
          </template>
        </template>
      </div>
    </div>
  </div>
</template>
