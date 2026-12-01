import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api, ApiError } from '../api/client'
import type { ExampleProject, ProjectWithCount } from '../api/types'

export const useSessionStore = defineStore('session', () => {
  const projects = ref<ProjectWithCount[]>([])
  const examples = ref<ExampleProject[]>([])
  const loading = ref(false)
  const error = ref('')

  async function loadProjects() {
    try {
      const data = await api.get<{ items: ProjectWithCount[] }>('/projects')
      projects.value = data.items
    } catch (err) {
      error.value = err instanceof ApiError ? err.message : '项目列表加载失败'
    }
  }

  async function loadExamples() {
    try {
      const data = await api.get<{ items: ExampleProject[] }>('/examples')
      examples.value = data.items
    } catch {
      examples.value = []
    }
  }

  async function createProject(prompt: string): Promise<string> {
    loading.value = true
    try {
      const data = await api.post<{ project: { id: string } }>('/projects', { prompt })
      return data.project.id
    } finally {
      loading.value = false
    }
  }

  async function rename(id: string, title: string) {
    await api.patch(`/projects/${id}`, { title })
    await loadProjects()
  }

  async function remove(id: string) {
    await api.del(`/projects/${id}`)
    projects.value = projects.value.filter((item) => item.id !== id)
  }

  async function fork(id: string): Promise<string> {
    const data = await api.post<{ project: { id: string } }>(`/projects/${id}/fork`)
    await loadProjects()
    return data.project.id
  }

  return { projects, examples, loading, error, loadProjects, loadExamples, createProject, rename, remove, fork }
})
