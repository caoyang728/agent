export type StepStatus = 'running' | 'done' | 'failed'
export type MessageStatus = 'done' | 'running' | 'canceled' | 'failed'

export interface Step {
  key: string
  name: string
  status: StepStatus
  detail?: Record<string, unknown>
  duration_ms?: number
}

export interface MessageError {
  code: string
  message: string
  model?: string
  duration_ms?: number
}

export interface MessageMeta {
  steps?: Step[]
  error?: MessageError | null
  version_id?: string
  version_seq?: number
  duration_ms?: number
  model?: string
  feedback?: 'up' | 'down'
  kind?: string
  seed?: boolean
}

export interface ChatMessage {
  id: string
  seq: number
  role: 'user' | 'agent' | 'system'
  content: string
  status: MessageStatus
  meta: MessageMeta
  created_at: string
}

export interface VersionMeta {
  id: string
  seq: number
  label: string
  source: 'initial' | 'edit' | 'rollback' | 'remix'
  is_rollback_of: string | null
  message_id: string | null
  size: number
  created_at: string
}

export interface VersionDetail extends VersionMeta {
  code_html: string
  spec: Record<string, unknown>
}

export interface Project {
  id: string
  title: string
  prompt: string
  is_example: boolean
  current_version_id: string | null
  share_token?: string | null
  created_at: string
  updated_at: string
}

export interface ProjectWithCount extends Project {
  version_count: number
}

export interface ExampleProject extends ProjectWithCount {
  current_version: VersionMeta | null
}

export interface ProjectDetail {
  project: Project
  readonly: boolean
  messages: ChatMessage[]
  versions: VersionMeta[]
  current_version: VersionMeta | null
}

export interface GenerationRecord {
  id: string
  message_id: string
  status: string
  error_code: string | null
  model: string
  started_at: string | null
  ended_at: string | null
}
