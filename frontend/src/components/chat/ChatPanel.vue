<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useSessionStore } from '../../stores/session'
import { useWorkspaceStore } from '../../stores/workspace'
import MessageItem from './MessageItem.vue'

const store = useWorkspaceStore()
const session = useSessionStore()
const router = useRouter()

const draft = ref('')
const listRef = ref<HTMLElement | null>(null)
const stickToBottom = ref(true)

const messagesSignature = computed(() =>
  store.messages.map((item) => `${item.status}:${item.meta.steps?.length || 0}:${item.content.length}`).join('|')
)

const placeholder = computed(() => {
  if (store.readonly) return '示例项目为只读，复制后可继续编辑'
  if (store.isViewingHistory) return '正在查看历史版本，发送将基于该版本创建新版本'
  return '继续描述你要的修改，例如：把主题换成蓝色'
})

function scrollToBottom() {
  const el = listRef.value
  if (!el) return
  el.scrollTop = el.scrollHeight
}

function onScroll() {
  const el = listRef.value
  if (!el) return
  stickToBottom.value = el.scrollHeight - el.scrollTop - el.clientHeight < 80
}

watch(messagesSignature, () => {
  if (stickToBottom.value) nextTick(scrollToBottom)
})

watch(
  () => store.projectId,
  () => nextTick(scrollToBottom)
)

async function submit() {
  const value = draft.value.trim()
  if (!value || store.readonly) return
  draft.value = ''
  await store.send(value)
}

function onKeydown(event: KeyboardEvent) {
  if (event.key !== 'Enter' || event.shiftKey || event.isComposing) return
  event.preventDefault()
  void submit()
}

async function forkExample() {
  if (!store.project) return
  const id = await session.fork(store.project.id)
  router.push({ name: 'workspace', params: { id } })
}
</script>

<template>
  <section class="flex h-full min-h-0 flex-col border-r border-slate-200 bg-white">
    <header class="flex h-12 shrink-0 items-center justify-between border-b border-slate-100 px-4">
      <div class="flex items-center gap-2 text-sm font-semibold text-slate-700">对话</div>
      <div class="text-xs text-slate-400">
        <span v-if="store.streaming">生成中 · {{ store.elapsed }}s</span>
        <span v-else-if="store.queuePosition">排队中 · 前面还有 {{ store.queuePosition }} 个</span>
        <span v-else>{{ store.messages.length }} 条消息</span>
      </div>
    </header>

    <div ref="listRef" class="flex-1 space-y-4 overflow-y-auto px-4 py-4" @scroll="onScroll">
      <div v-if="!store.messages.length" class="rounded-xl border border-dashed border-slate-200 px-4 py-8 text-center">
        <p class="text-sm text-slate-500">还没有对话</p>
        <p class="mt-1 text-xs text-slate-400">描述你想要的应用，智能体会开始工作</p>
      </div>

      <MessageItem v-for="message in store.messages" :key="message.id" :message="message" />
    </div>

    <div v-if="store.readonly" class="shrink-0 border-t border-slate-100 bg-slate-50 px-4 py-4">
      <p class="mb-2 text-xs text-slate-500">这是内置示例项目，只读。复制一份即可继续用对话修改。</p>
      <button
        class="w-full rounded-xl bg-brand-600 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-700"
        @click="forkExample"
      >
        复制为我的项目
      </button>
    </div>

    <div v-else class="shrink-0 border-t border-slate-100 px-3 py-3">
      <div v-if="store.pending.length" class="mb-2 space-y-1">
        <div
          v-for="(item, index) in store.pending"
          :key="item.id"
          class="flex items-center gap-2 rounded-lg bg-amber-50 px-2.5 py-1.5 text-[11px] text-amber-700"
        >
          <span class="shrink-0 font-medium">排队 {{ index + 1 }}</span>
          <span class="truncate">{{ item.content }}</span>
          <button class="ml-auto shrink-0 text-amber-600 hover:text-amber-800" @click="store.dropPending(item.id)">
            取消
          </button>
        </div>
      </div>
      <div class="rounded-xl border border-slate-200 bg-white px-3 py-2 focus-within:border-brand-500">
        <textarea
          v-model="draft"
          rows="2"
          class="w-full resize-none border-0 text-sm outline-none placeholder:text-slate-400"
          :placeholder="placeholder"
          @keydown="onKeydown"
        ></textarea>
        <div class="mt-1 flex items-center justify-between">
          <span class="text-[11px] text-slate-400">
            Enter 发送 · Shift + Enter 换行<template v-if="store.streaming"> · 生成中发送会排队</template>
          </span>
          <div class="flex items-center gap-2">
            <button
              v-if="store.streaming"
              class="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:border-red-300 hover:text-red-500"
              @click="store.cancel()"
            >
              停止
            </button>
            <button
              class="rounded-lg bg-brand-600 px-4 py-1.5 text-xs font-semibold text-white transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-40"
              :disabled="!draft.trim()"
              @click="submit"
            >
              {{ store.streaming ? '加入队列' : '发送' }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
