<script setup lang="ts">
import { ref } from 'vue'
import type { Step } from '../../api/types'

defineProps<{ steps: Step[] }>()

const expanded = ref<Record<string, boolean>>({})

function toggle(key: string) {
  expanded.value = { ...expanded.value, [key]: !expanded.value[key] }
}

function detailText(detail?: Record<string, unknown>): string {
  if (!detail) return ''
  return Object.entries(detail)
    .filter(([, value]) => value !== null && value !== undefined && value !== '')
    .map(([key, value]) => {
      if (Array.isArray(value)) return `${key}: ${value.join(' / ')}`
      if (typeof value === 'object') return `${key}: ${JSON.stringify(value)}`
      return `${key}: ${value}`
    })
    .join(' · ')
}
</script>

<template>
  <ul class="space-y-1.5">
    <li v-for="step in steps" :key="step.key">
      <button
        class="flex w-full items-center gap-2 text-left text-xs"
        :class="step.status === 'running' ? 'text-slate-700' : 'text-slate-500'"
        @click="toggle(step.key)"
      >
        <span class="flex h-4 w-4 shrink-0 items-center justify-center">
          <span
            v-if="step.status === 'running'"
            class="h-2 w-2 animate-pulse rounded-full bg-amber-500"
          ></span>
          <svg v-else-if="step.status === 'done'" viewBox="0 0 20 20" class="h-4 w-4 text-brand-600" fill="currentColor">
            <path
              fill-rule="evenodd"
              d="M16.7 5.3a1 1 0 010 1.4l-7.5 7.5a1 1 0 01-1.4 0L3.3 9.7a1 1 0 111.4-1.4l3.8 3.8 6.8-6.8a1 1 0 011.4 0z"
              clip-rule="evenodd"
            />
          </svg>
          <svg v-else viewBox="0 0 20 20" class="h-4 w-4 text-red-500" fill="currentColor">
            <path
              fill-rule="evenodd"
              d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-11a1 1 0 10-2 0v4a1 1 0 102 0V7zm-1 8a1 1 0 100-2 1 1 0 000 2z"
              clip-rule="evenodd"
            />
          </svg>
        </span>
        <span :class="step.status === 'running' ? 'font-semibold' : ''">{{ step.name }}</span>
        <span v-if="step.duration_ms" class="text-[11px] text-slate-400">{{ (step.duration_ms / 1000).toFixed(1) }}s</span>
        <span v-if="step.status === 'running'" class="text-[11px] text-amber-600">进行中</span>
      </button>
      <p
        v-if="expanded[step.key] && detailText(step.detail)"
        class="ml-6 mt-1 rounded-lg bg-slate-50 px-2 py-1.5 font-mono text-[11px] leading-relaxed text-slate-500"
      >
        {{ detailText(step.detail) }}
      </p>
    </li>
  </ul>
</template>
