<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, ApiError } from '../api/client'
import { useSessionStore } from '../stores/session'
import type { ProjectWithCount } from '../api/types'

const router = useRouter()
const session = useSessionStore()

const prompt = ref('')
const submitting = ref(false)
const error = ref('')
const modelLabel = ref('')

const templates = [
  {
    icon: '☕',
    label: '落地页',
    desc: '首屏 + 价格表 + 订阅表单',
    text: '做一个手冲咖啡订阅落地页，包含三档价格表和订阅表单，主色调用墨绿',
  },
  {
    icon: '🧩',
    label: '任务看板',
    desc: '三列拖拽 + 快速新增',
    text: '做一个团队任务看板，支持拖拽任务卡片和快速新增',
  },
  {
    icon: '📝',
    label: '报名表单',
    desc: '校验 + 提交记录',
    text: '做一个线下活动报名表，含姓名手机号校验和已报名列表',
  },
  {
    icon: '🧑‍💻',
    label: '个人主页',
    desc: '技能 + 项目 + 联系',
    text: '做一个开发者个人主页，展示技能标签、项目列表和联系表单',
  },
]

async function submit() {
  const value = prompt.value.trim()
  if (!value || submitting.value) return
  submitting.value = true
  error.value = ''
  try {
    const id = await session.createProject(value)
    router.push({ name: 'workspace', params: { id } })
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '创建失败，请重试'
  } finally {
    submitting.value = false
  }
}

function useSuggestion(text: string) {
  prompt.value = text
}

function openProject(project: ProjectWithCount) {
  router.push({ name: 'workspace', params: { id: project.id } })
}

async function rename(project: ProjectWithCount) {
  const title = window.prompt('重命名项目', project.title)
  if (!title || !title.trim()) return
  try {
    await session.rename(project.id, title.trim())
  } catch {
    window.alert('重命名失败')
  }
}

async function remove(project: ProjectWithCount) {
  if (!window.confirm(`删除项目「${project.title}」？该操作不可恢复。`)) return
  try {
    await session.remove(project.id)
  } catch {
    window.alert('删除失败')
  }
}

function formatTime(value: string) {
  const date = new Date(value)
  return `${date.getMonth() + 1}月${date.getDate()}日 ${String(date.getHours()).padStart(2, '0')}:${String(
    date.getMinutes()
  ).padStart(2, '0')}`
}

onMounted(async () => {
  await Promise.all([session.loadProjects(), session.loadExamples()])
  try {
    const health = await api.get<{ mock_llm: boolean; model: string }>('/health')
    modelLabel.value = health.mock_llm ? '模板演示模式' : health.model
  } catch {
    /* 健康检查失败不影响主流程 */
  }
})
</script>

<template>
  <div class="min-h-full">
    <header class="border-b border-slate-200 bg-white/80 backdrop-blur">
      <div class="mx-auto flex h-16 max-w-5xl items-center justify-between px-6">
        <div class="flex items-center gap-2 text-lg font-bold tracking-tight">
          <span class="inline-block h-3 w-3 rounded bg-brand-600"></span>
          AtomLite
        </div>
        <div class="flex items-center gap-3">
          <span
            v-if="modelLabel"
            class="rounded-full bg-brand-50 px-2.5 py-1 text-[11px] font-medium text-brand-700"
            :title="modelLabel === '模板演示模式' ? '未配置模型 key，使用内置模板' : '当前调用的模型'"
          >
            {{ modelLabel }}
          </span>
        </div>
      </div>
    </header>

    <main class="mx-auto max-w-5xl px-6 pb-24">
      <section class="pt-16 text-center">
        <p class="mb-3 inline-block rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">
          智能体协作 · 对话即开发
        </p>
        <h1 class="text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl">
          用一句话，得到一个能用的网页应用
        </h1>
        <p class="mx-auto mt-3 max-w-xl text-sm text-slate-500">
          描述你想要的东西，智能体会拆解需求、生成规格、写出单文件网页，并在沙箱里直接跑起来。每次生成都是一个可回滚的版本。
        </p>
      </section>

      <section class="mx-auto mt-10 max-w-2xl">
        <div class="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <textarea
            v-model="prompt"
            rows="4"
            class="w-full resize-none border-0 text-sm outline-none placeholder:text-slate-400"
            placeholder="例如：做一个手冲咖啡订阅落地页，包含价格表和订阅表单…"
            @keydown.enter.exact.prevent="submit"
          ></textarea>
          <div class="mt-2 flex items-center justify-between">
            <span class="text-xs text-slate-400">Enter 发送 · Shift + Enter 换行</span>
            <button
              class="rounded-xl bg-brand-600 px-5 py-2 text-sm font-semibold text-white transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
              :disabled="submitting || !prompt.trim()"
              @click="submit"
            >
              {{ submitting ? '创建中…' : '开始生成' }}
            </button>
          </div>
        </div>
        <p v-if="error" class="mt-2 text-sm text-red-500">{{ error }}</p>

        <div class="mt-6">
          <div class="mb-2 flex items-center justify-between">
            <span class="text-xs font-semibold text-slate-700">模板库</span>
            <span class="text-[11px] text-slate-400">点一下直接填入需求</span>
          </div>
          <div class="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <button
              v-for="item in templates"
              :key="item.label"
              class="rounded-xl border border-slate-200 bg-white p-3 text-left transition hover:border-brand-500 hover:shadow-sm"
              @click="useSuggestion(item.text)"
            >
              <div class="text-lg leading-none">{{ item.icon }}</div>
              <div class="mt-1.5 text-xs font-semibold text-slate-800">{{ item.label }}</div>
              <div class="mt-0.5 line-clamp-2 text-[11px] leading-relaxed text-slate-400">{{ item.desc }}</div>
            </button>
          </div>
        </div>
      </section>

      <section v-if="session.examples.length" class="mt-16">
        <h2 class="mb-3 text-sm font-semibold text-slate-700">示例项目（无需模型额度，可直接体验）</h2>
        <div class="grid gap-3 sm:grid-cols-2">
          <button
            v-for="item in session.examples"
            :key="item.id"
            class="group rounded-2xl border border-slate-200 bg-white p-5 text-left transition hover:border-brand-500"
            @click="openProject(item)"
          >
            <div class="flex items-center justify-between">
              <span class="text-sm font-semibold text-slate-900">{{ item.title }}</span>
              <span class="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] text-slate-500">
                {{ item.version_count }} 个版本
              </span>
            </div>
            <p class="mt-2 line-clamp-2 text-xs text-slate-500">{{ item.prompt }}</p>
            <span class="mt-3 inline-block text-xs font-medium text-brand-600 group-hover:underline">
              打开并预览 →
            </span>
          </button>
        </div>
      </section>

      <section class="mt-16">
        <div class="mb-3 flex items-center justify-between">
          <h2 class="text-sm font-semibold text-slate-700">我的项目</h2>
          <span class="text-xs text-slate-400">{{ session.projects.length }} 个</span>
        </div>

        <p v-if="session.error" class="mb-3 rounded-xl bg-red-50 px-4 py-2 text-xs text-red-600">
          {{ session.error }}，请刷新重试
        </p>

        <div v-if="session.projects.length" class="divide-y divide-slate-100 overflow-hidden rounded-2xl border border-slate-200 bg-white">
          <div
            v-for="item in session.projects"
            :key="item.id"
            class="flex items-center justify-between gap-4 px-5 py-4 transition hover:bg-slate-50"
          >
            <button class="min-w-0 flex-1 text-left" @click="openProject(item)">
              <div class="truncate text-sm font-semibold text-slate-900">{{ item.title }}</div>
              <div class="mt-1 truncate text-xs text-slate-400">
                {{ formatTime(item.updated_at) }} · {{ item.version_count }} 个版本
              </div>
            </button>
            <div class="flex shrink-0 items-center gap-3 text-xs">
              <button class="text-slate-400 hover:text-brand-600" @click="rename(item)">重命名</button>
              <button class="text-slate-400 hover:text-red-500" @click="remove(item)">删除</button>
            </div>
          </div>
        </div>

        <div v-else class="rounded-2xl border border-dashed border-slate-300 bg-white/60 px-6 py-12 text-center">
          <p class="text-sm text-slate-500">还没有项目</p>
          <p class="mt-1 text-xs text-slate-400">在上面输入一句话，或者点一个示例需求开始</p>
        </div>
      </section>
    </main>
  </div>
</template>
