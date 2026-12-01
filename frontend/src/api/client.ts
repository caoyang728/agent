const ANON_KEY_STORAGE = 'atomlite.anon_key'

export class ApiError extends Error {
  code: string
  status: number

  constructor(message: string, code: string, status: number) {
    super(message)
    this.code = code
    this.status = status
  }
}

export function getAnonKey(): string {
  let key = localStorage.getItem(ANON_KEY_STORAGE)
  if (!key) {
    key = 'anon_' + Math.random().toString(36).slice(2, 10) + Date.now().toString(36)
    localStorage.setItem(ANON_KEY_STORAGE, key)
  }
  return key
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    'X-Anon-Key': getAnonKey(),
    ...((init.headers as Record<string, string>) || {}),
  }
  if (init.body) headers['Content-Type'] = 'application/json'

  const response = await fetch(`/api${path}`, { ...init, headers })

  if (response.status === 204) {
    return undefined as T
  }

  let payload: unknown = null
  const text = await response.text()
  if (text) {
    try {
      payload = JSON.parse(text)
    } catch {
      payload = { detail: text }
    }
  }

  if (!response.ok) {
    const detail = (payload as { detail?: unknown })?.detail
    let code = 'INTERNAL'
    let message = '出了点问题，请重试'
    if (typeof detail === 'string') {
      message = detail
    } else if (detail && typeof detail === 'object') {
      const obj = detail as { code?: string; message?: string }
      code = obj.code || code
      message = obj.message || message
    }
    throw new ApiError(message, code, response.status)
  }

  return payload as T
}

export const api = {
  get: <T>(path: string) => request<T>(path, { method: 'GET' }),
  post: <T>(path: string, body?: unknown) =>
    request<T>(path, { method: 'POST', body: body === undefined ? undefined : JSON.stringify(body) }),
  patch: <T>(path: string, body: unknown) =>
    request<T>(path, { method: 'PATCH', body: JSON.stringify(body) }),
  del: <T>(path: string) => request<T>(path, { method: 'DELETE' }),
}

/** 埋点上报：失败静默，不打扰用户操作 */
export function track(name: string, props: Record<string, string | number | boolean> = {}): void {
  void fetch('/api/events', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Anon-Key': getAnonKey() },
    body: JSON.stringify({ name, props }),
    keepalive: true,
  }).catch(() => {
    /* 埋点不是主链路，丢弃即可 */
  })
}

export function errorText(code: string, fallback: string): string {
  const map: Record<string, string> = {
    GEN_BUSY: '当前有任务进行中，完成后再继续',
    GEN_QUOTA: '今日次数已用完，可打开示例项目体验',
    GEN_QUEUE_FULL: '当前排队人数较多，请稍后重试',
    MODEL_TIMEOUT: '生成超时了，可以重试一次',
    MODEL_RATE_LIMIT: '模型服务繁忙，请稍后重试',
    MODEL_UNAVAILABLE: '模型服务暂不可用，请稍后重试',
    OUTPUT_TRUNCATED: '内容太长被中断，建议把需求拆小',
    OUTPUT_INVALID: '这次生成结果不完整，已保留上一版',
    VERSION_TOO_LARGE: '生成内容过大，请缩小需求范围',
    VERSION_LIMIT: '版本已达上限，请先清理旧版本',
    CANCELED: '已停止，已完成的部分已保留',
    SERVICE_RESTART: '服务刚重启，任务已中断，请重试',
    INTERNAL: '出了点问题，已记录，请重试',
  }
  return map[code] || fallback
}
