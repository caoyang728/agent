import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api, errorText, getAnonKey, track } from '../api/client'
import type {
  ChatMessage,
  GenerationRecord,
  Project,
  ProjectDetail,
  Step,
  VersionDetail,
  VersionMeta,
} from '../api/types'

interface StreamEvent {
  seq?: number
  type: string
  key?: string
  name?: string
  status?: string
  detail?: Record<string, unknown>
  text?: string
  code?: string
  message?: string
  id?: string
  label?: string
  source?: string
  position?: number
  duration_ms?: number
  level?: string
  project_title?: string
}

export const useWorkspaceStore = defineStore('workspace', () => {
  const projectId = ref('')
  const project = ref<Project | null>(null)
  const readonly = ref(false)
  const messages = ref<ChatMessage[]>([])
  const versions = ref<VersionMeta[]>([])
  const currentVersionId = ref<string | null>(null)
  const viewingVersionId = ref<string | null>(null)
  const htmlCache = ref<Record<string, string>>({})

  const loading = ref(false)
  const loadError = ref('')
  const streaming = ref(false)
  const streamingCode = ref('')
  const generationId = ref<string | null>(null)
  const activeMessageId = ref<string | null>(null)
  const queuePosition = ref<number | null>(null)
  const elapsed = ref(0)
  const notice = ref('')
  const pending = ref<{ id: string; content: string }[]>([])

  let source: EventSource | null = null
  let timer: ReturnType<typeof setInterval> | null = null
  let noticeTimer: ReturnType<typeof setTimeout> | null = null
  let lastSeq = 0

  const viewingHtml = computed(() => (viewingVersionId.value ? htmlCache.value[viewingVersionId.value] || '' : ''))
  const viewingVersion = computed(
    () => versions.value.find((item) => item.id === viewingVersionId.value) || null
  )
  const isViewingHistory = computed(
    () => !!viewingVersionId.value && viewingVersionId.value !== currentVersionId.value
  )
  const activeMessage = computed(() => messages.value.find((item) => item.id === activeMessageId.value) || null)

  function notify(text: string) {
    notice.value = text
    if (noticeTimer) clearTimeout(noticeTimer)
    noticeTimer = setTimeout(() => {
      notice.value = ''
    }, 6000)
  }

  function patchMessage(id: string, patch: (message: ChatMessage) => void) {
    const target = messages.value.find((item) => item.id === id)
    if (target) patch(target)
  }

  function upsertStep(id: string, key: string, patch: Partial<Step> & { name?: string }) {
    patchMessage(id, (message) => {
      if (!message.meta.steps) message.meta.steps = []
      const index = message.meta.steps.findIndex((step) => step.key === key)
      if (index >= 0) {
        message.meta.steps[index] = { ...message.meta.steps[index], ...patch }
      } else {
        message.meta.steps.push({
          key,
          name: patch.name || key,
          status: (patch.status as Step['status']) || 'running',
          detail: patch.detail,
          duration_ms: patch.duration_ms,
        })
      }
    })
  }

  function startTimer() {
    stopTimer()
    elapsed.value = 0
    timer = setInterval(() => {
      elapsed.value += 1
    }, 1000)
  }

  function stopTimer() {
    if (timer) {
      clearInterval(timer)
      timer = null
    }
  }

  function closeStream() {
    if (source) {
      source.close()
      source = null
    }
    stopTimer()
  }

  function versionHtml(versionId: string): string {
    return htmlCache.value[versionId] || ''
  }

  async function ensureHtml(versionId: string | null | undefined) {
    if (!versionId || htmlCache.value[versionId]) return
    const data = await api.get<{ version: VersionDetail }>(`/versions/${versionId}`)
    htmlCache.value = { ...htmlCache.value, [versionId]: data.version.code_html }
  }

  async function load(id: string) {
    loading.value = true
    loadError.value = ''
    closeStream()
    streaming.value = false
    pending.value = []
    try {
      const data = await api.get<ProjectDetail>(`/projects/${id}`)
      projectId.value = id
      project.value = data.project
      readonly.value = data.readonly
      messages.value = data.messages
      versions.value = [...data.versions].sort((a, b) => b.seq - a.seq)
      currentVersionId.value = data.current_version?.id || null
      viewingVersionId.value = data.current_version?.id || null
      if (data.current_version) {
        await ensureHtml(data.current_version.id)
      }
      await resumeRunningGeneration()
    } catch (err) {
      loadError.value = err instanceof Error ? err.message : '项目加载失败'
    } finally {
      loading.value = false
    }
  }

  async function resumeRunningGeneration() {
    try {
      const data = await api.get<{ items: GenerationRecord[] }>(`/projects/${projectId.value}/generations`)
      const running = data.items.find((item) => item.status === 'running' || item.status === 'canceling')
      if (!running) return
      const message = messages.value.find((item) => item.id === running.message_id)
      if (!message) return
      streamingCode.value = ''
      connect(running.id, message.id)
    } catch {
      /* 恢复失败不阻塞页面 */
    }
  }

  function connect(gid: string, messageId: string) {
    closeStream()
    generationId.value = gid
    activeMessageId.value = messageId
    streaming.value = true
    lastSeq = 0
    startTimer()

    const url = `/api/generations/${gid}/stream?anon_key=${encodeURIComponent(getAnonKey())}&last_seq=0`
    source = new EventSource(url)
    source.onmessage = (event: MessageEvent) => {
      let payload: StreamEvent
      try {
        payload = JSON.parse(event.data)
      } catch {
        return
      }
      if (payload.seq && payload.seq <= lastSeq) return
      if (payload.seq) lastSeq = payload.seq
      handleEvent(payload, messageId)
    }
  }

  function handleEvent(payload: StreamEvent, messageId: string) {
    switch (payload.type) {
      case 'step': {
        if (!payload.key) return
        upsertStep(messageId, payload.key, {
          name: payload.name,
          status: (payload.status as Step['status']) || 'running',
          detail: payload.detail,
          duration_ms: payload.duration_ms,
        })
        break
      }
      case 'delta': {
        streamingCode.value += payload.text || ''
        break
      }
      case 'version': {
        void onVersion(payload, messageId)
        break
      }
      case 'queue': {
        queuePosition.value = payload.position ?? null
        break
      }
      case 'notice': {
        notify(payload.message || '')
        break
      }
      case 'error': {
        const code = payload.code || 'INTERNAL'
        patchMessage(messageId, (message) => {
          message.status = code === 'CANCELED' ? 'canceled' : 'failed'
          message.meta.error = {
            code,
            message: errorText(code, payload.message || ''),
            model: message.meta.model,
            duration_ms: elapsed.value * 1000,
          }
          if (!message.content) message.content = errorText(code, payload.message || '')
        })
        break
      }
      case 'done': {
        finishStream(messageId, payload.duration_ms, payload.project_title)
        break
      }
    }
  }

  async function onVersion(payload: StreamEvent, messageId: string) {
    if (!payload.id) return
    try {
      const data = await api.get<{ version: VersionDetail }>(`/versions/${payload.id}`)
      const version = data.version
      htmlCache.value = { ...htmlCache.value, [version.id]: version.code_html }
      if (!versions.value.some((item) => item.id === version.id)) {
        const { code_html, spec, ...meta } = version
        versions.value = [meta, ...versions.value].sort((a, b) => b.seq - a.seq)
      }
      currentVersionId.value = version.id
      viewingVersionId.value = version.id
      patchMessage(messageId, (message) => {
        message.meta.version_id = version.id
        message.meta.version_seq = version.seq
        message.content = `已生成 ${version.label}（${version.code_html.length} 字符），右侧可以直接试用。`
      })
    } catch {
      notify('版本已生成，但预览加载失败，可刷新重试')
    }
  }

  function finishStream(messageId: string, durationMs?: number, projectTitle?: string) {
    streaming.value = false
    queuePosition.value = null
    closeStream()
    if (projectTitle && project.value && project.value.title !== projectTitle) {
      project.value = { ...project.value, title: projectTitle }
    }
    patchMessage(messageId, (message) => {
      if (message.status === 'running') message.status = 'done'
      if (durationMs) message.meta.duration_ms = durationMs
      if (!message.content && message.status === 'done') message.content = '已完成生成。'
    })
    void refreshVersions()
    const next = pending.value[0]
    if (next) {
      pending.value = pending.value.slice(1)
      void send(next.content)
    }
  }

  function dropPending(id: string) {
    pending.value = pending.value.filter((item) => item.id !== id)
  }

  async function refreshVersions() {
    try {
      const data = await api.get<{ items: VersionMeta[] }>(`/projects/${projectId.value}/versions`)
      versions.value = data.items
    } catch {
      /* ignore */
    }
  }

  async function send(content: string) {
    if (!projectId.value || readonly.value) return
    const text = content.trim()
    if (!text) return
    // 生成中继续发送：进本地队列，当前任务结束后自动依次执行
    if (streaming.value) {
      pending.value = [...pending.value, { id: `q${Date.now()}${Math.random().toString(36).slice(2, 6)}`, content: text }]
      notify('已加入队列，当前任务完成后自动执行')
      return
    }
    try {
      const base = viewingVersionId.value || currentVersionId.value
      const data = await api.post<{
        user_message: ChatMessage
        agent_message: ChatMessage
        generation_id: string
      }>(`/projects/${projectId.value}/messages`, { content: text, base_version_id: base })
      messages.value.push(data.user_message, data.agent_message)
      streamingCode.value = ''
      connect(data.generation_id, data.agent_message.id)
    } catch (err) {
      const code = (err as { code?: string }).code || 'INTERNAL'
      notify(errorText(code, err instanceof Error ? err.message : '发送失败'))
    }
  }

  async function cancel() {
    if (!generationId.value) return
    try {
      await api.post(`/generations/${generationId.value}/cancel?anon_key=${encodeURIComponent(getAnonKey())}`)
    } catch {
      notify('停止失败，请稍后再试')
    }
  }

  async function selectVersion(versionId: string) {
    await ensureHtml(versionId)
    viewingVersionId.value = versionId
  }

  async function rollback(versionId: string) {
    try {
      const data = await api.post<{ version: VersionDetail; message: ChatMessage; project: { id: string } }>(
        `/versions/${versionId}/rollback`
      )
      htmlCache.value = { ...htmlCache.value, [data.version.id]: data.version.code_html }
      messages.value.push(data.message)
      currentVersionId.value = data.version.id
      viewingVersionId.value = data.version.id
      await refreshVersions()
      notify(`已回滚，生成新版本 ${data.version.label}`)
    } catch (err) {
      notify(err instanceof Error ? err.message : '回滚失败')
    }
  }

  async function removeVersion(versionId: string) {
    try {
      await api.del(`/versions/${versionId}`)
      versions.value = versions.value.filter((item) => item.id !== versionId)
      if (viewingVersionId.value === versionId) viewingVersionId.value = currentVersionId.value
      notify('版本已删除')
    } catch (err) {
      notify((err as { message?: string }).message || '删除失败')
    }
  }

  async function remix(versionId: string): Promise<string | null> {
    try {
      const data = await api.post<{ project: { id: string } }>(`/versions/${versionId}/remix`)
      notify('已 Remix 为新项目')
      return data.project.id
    } catch (err) {
      notify((err as { message?: string }).message || 'Remix 失败')
      return null
    }
  }

  async function share(versionId: string): Promise<string> {
    const data = await api.post<{ path: string }>(`/versions/${versionId}/share`)
    const url = `${window.location.origin}${data.path}`
    try {
      await navigator.clipboard.writeText(url)
      notify(`分享链接已复制：${url}`)
    } catch {
      notify(`分享链接：${url}`)
    }
    return url
  }

  async function exportHtml(versionId: string) {
    await ensureHtml(versionId)
    const html = htmlCache.value[versionId] || ''
    const version = versions.value.find((item) => item.id === versionId)
    const name = `${project.value?.title || 'app'}-V${version?.seq || 1}.html`
    const blob = new Blob([html], { type: 'text/html;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = name
    link.click()
    URL.revokeObjectURL(url)
    track('export_clicked', {
      version_id: versionId,
      version_seq: version?.seq || 1,
      chars: html.length,
    })
  }

  async function regenerate(message: ChatMessage) {
    const index = messages.value.findIndex((item) => item.id === message.id)
    const prompt = index > 0 ? messages.value[index - 1].content : message.content
    await send(prompt)
  }

  async function feedback(message: ChatMessage, value: 'up' | 'down') {
    patchMessage(message.id, (item) => {
      item.meta.feedback = item.meta.feedback === value ? undefined : value
    })
    try {
      await api.post(`/messages/${message.id}/feedback`, { value })
    } catch {
      /* 反馈失败不影响主流程 */
    }
  }

  function reselectCurrent() {
    viewingVersionId.value = currentVersionId.value
  }

  function dispose() {
    closeStream()
    streaming.value = false
  }

  return {
    projectId,
    project,
    readonly,
    messages,
    versions,
    currentVersionId,
    viewingVersionId,
    viewingHtml,
    viewingVersion,
    isViewingHistory,
    loading,
    loadError,
    streaming,
    streamingCode,
    generationId,
    activeMessage,
    activeMessageId,
    queuePosition,
    elapsed,
    notice,
    pending,
    dropPending,
    load,
    send,
    cancel,
    selectVersion,
    rollback,
    removeVersion,
    remix,
    share,
    ensureHtml,
    versionHtml,
    exportHtml,
    regenerate,
    feedback,
    reselectCurrent,
    dispose,
    notify,
  }
})
