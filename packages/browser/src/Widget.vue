<script setup lang="ts">
import { computed, onBeforeUnmount, ref, useId, watch } from 'vue'
import { isSlider, isTextClick, isGrid, StarLockClient } from '@starlock/core'
import type { Point, State, VerificationResult } from '@starlock/core'
import PuzzleSlider from './PuzzleSlider.vue'
import TextClick from './TextClick.vue'
import SemanticGrid from './SemanticGrid.vue'
import logoSvg from '../../../assets/brand/starlock.svg?raw'
import mark from '../../../assets/brand/starlock-loader.svg?raw'
// Only the local, bundled artwork is inserted into the shadow root.
const introMark = mark.replaceAll('repeatCount="indefinite"', 'repeatCount="1"')
const logo = `data:image/svg+xml,${encodeURIComponent(logoSvg)}`

const props = defineProps<{ siteKey: string; sessionTicket?: string; apiBase?: string; transport?: typeof fetch; deferStart?: boolean }>()
const emit = defineEmits<{ success: [result: VerificationResult]; challenge: []; expire: []; error: [code: string] }>()
const state = ref<State>({ status: 'idle', message: '' })
const answer = ref('')
const clickPoints = ref<Point[]>([])
const selectedTiles = ref<string[]>([])
const input = ref<HTMLInputElement>()
const inputId = useId()
const statusId = useId()
let client: StarLockClient | undefined
let unsubscribe: (() => void) | undefined
const busy = computed(() => ['loading', 'verifying'].includes(state.value.status))
const markMode = computed(() => {
  if (state.value.status === 'loading') return 'sl-wait'
  return state.value.challenge && ['ready', 'verifying'].includes(state.value.status) ? 'sl-intro' : ''
})
const slider = computed(() => state.value.challenge && isSlider(state.value.challenge) ? state.value.challenge : undefined)
const clickChallenge = computed(() => state.value.challenge && isTextClick(state.value.challenge) ? state.value.challenge : undefined)
const gridChallenge = computed(() => state.value.challenge && isGrid(state.value.challenge) ? state.value.challenge : undefined)
const selection = computed(() => clickChallenge.value || gridChallenge.value)
const textChallenge = computed(() => {
  const challenge = state.value.challenge
  return challenge && !isSlider(challenge) && !isTextClick(challenge) && !isGrid(challenge) ? challenge : undefined
})
const gifChallenge = computed(() => textChallenge.value?.challenge_type === 'gif_letters' ? textChallenge.value : undefined)
const gifSource = ref('')
let replay = 0
watch(gifChallenge, challenge => {
  gifSource.value = challenge && !globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches ? challenge.payload.image : ''
})
function replayGif() {
  // A distinct data URL restarts playback without a request or a new challenge.
  gifSource.value = gifChallenge.value?.payload.image.replace('data:image/gif;', `data:image/gif;replay=${++replay};`) ?? ''
}
const canSubmit = computed(() => state.value.status === 'ready' && (clickChallenge.value
  ? clickPoints.value.length === clickChallenge.value.payload.required_clicks
  : gridChallenge.value ? selectedTiles.value.length > 0
    : gifChallenge.value ? /^[A-Za-z]{4}$/.test(answer.value) : !!answer.value.trim()))
function submit() {
  if (!canSubmit.value) return
  void client?.verify(clickChallenge.value ? { points: clickPoints.value }
    : gridChallenge.value ? { tile_ids: selectedTiles.value } : answer.value)
}

watch(() => [props.siteKey, props.sessionTicket, props.apiBase], () => {
  unsubscribe?.()
  client?.destroy()
  answer.value = ''
  client = new StarLockClient({ siteKey: props.siteKey, sessionTicket: props.sessionTicket, apiBase: props.apiBase,
    onSuccess: result => emit('success', result), onExpire: () => emit('expire') }, props.transport)
  unsubscribe = client.subscribe(next => {
    const newChallenge = next.challenge?.challenge_id !== state.value.challenge?.challenge_id
    if (newChallenge) { clickPoints.value = []; selectedTiles.value = [] }
    state.value = next
    if (newChallenge && next.status === 'ready') emit('challenge')
    if (next.status === 'error' && next.errorCode) emit('error', next.errorCode)
  })
  if (!props.deferStart) void client.initialize()
}, { immediate: true })

function start() {
  if (client?.state.status === 'idle') void client.initialize()
  else if (client?.state.status === 'ready') emit('challenge')
  else if (client?.state.status === 'error' || client?.state.status === 'expired') void refresh()
}
async function refresh() { answer.value = ''; await client?.refresh(); input.value?.focus() }
async function reset(ticket?: string, defer = false) { answer.value = ''; await client?.reset(ticket, { defer }) }
onBeforeUnmount(() => { unsubscribe?.(); client?.destroy() })
defineExpose({ start, refresh, reset })
</script>

<template>
  <section class="sl-widget" :class="{ 'sl-rotation-widget': state.challenge?.challenge_type === 'rotate' }" aria-label="星锁人机验证" :aria-busy="busy">
    <div class="sl-heading">
      <span :key="markMode === 'sl-wait' ? 'loading' : state.challenge?.challenge_id" class="sl-brand-icon" :class="markMode">
        <img class="sl-logo sl-still" :src="logo" width="24" height="24" alt="星锁 Logo" />
        <span v-if="markMode" class="sl-mark" aria-hidden="true" v-html="markMode === 'sl-wait' ? mark : introMark"></span>
      </span>
      <strong>星锁验证</strong>
    </div>
    <div v-if="state.status === 'success'" class="sl-success" role="status">
      <span class="sl-pass-mark" aria-hidden="true">
        <span class="sl-pass-orbit"><i></i><i></i><i></i></span>
        <svg viewBox="0 0 48 48" class="sl-pass-shield">
          <path class="sl-pass-shape" d="M24 4.5 39 10v11.5c0 10-6.4 17.3-15 20-8.6-2.7-15-10-15-20V10z" />
          <path class="sl-pass-tick" d="m16.5 24.5 5.2 5.2L32 19.2" />
        </svg>
      </span>
      <strong>验证通过</strong><p>本次验证已完成</p>
      <small class="sl-pass-brand">星锁 StarLock · 星梦科技</small>
    </div>
    <form v-else @submit.prevent="submit">
      <p class="sl-instruction">{{ state.challenge?.payload.instruction || '正在准备验证…' }}</p>
      <TextClick v-if="clickChallenge" :key="clickChallenge.challenge_id" :challenge="clickChallenge" :disabled="state.status !== 'ready'"
        @change="clickPoints = $event" @error="emit('error', $event)" />
      <SemanticGrid v-else-if="gridChallenge" :key="gridChallenge.challenge_id" :challenge="gridChallenge" :disabled="state.status !== 'ready'"
        @change="selectedTiles = $event" @error="emit('error', $event)" />
      <PuzzleSlider v-else-if="slider" :key="slider.challenge_id" :challenge="slider" :disabled="state.status !== 'ready'"
        @verify="client?.verify($event)" @error="emit('error', $event)" />
      <div v-else class="sl-image-frame">
        <template v-if="gifChallenge">
          <img v-if="gifSource" :key="gifSource" :src="gifSource" alt="四个字母原地闪烁，另两个字母反向穿行" width="280" height="88" />
          <span v-else class="sl-loading">点击播放查看字母</span>
        </template>
        <img v-else-if="textChallenge" :src="textChallenge.payload.image" alt="需要识别的验证码图片" width="280" height="88" />
        <span v-else class="sl-loading">{{ state.status === 'error' ? '暂时无法加载题目' : '正在连接验证服务' }}</span>
        <div v-if="state.status === 'loading' && state.challenge" class="sl-overlay">正在换一题…</div>
      </div>
      <button v-if="gifChallenge" class="sl-gif-replay" type="button" :disabled="busy" @click="replayGif">{{ gifSource ? '重播动画' : '播放动画' }}</button>
      <label v-if="!slider && !selection" class="sl-label" :for="inputId">验证答案</label>
      <div v-if="!slider && !selection" class="sl-input-row"><input :id="inputId" ref="input" v-model="answer" :inputmode="textChallenge?.payload.input_mode || 'text'"
        :maxlength="gifChallenge ? 4 : 32" autocomplete="off" autocapitalize="characters" spellcheck="false" :placeholder="gifChallenge ? '输入 4 个字母' : '输入图片答案'"
        :disabled="state.status !== 'ready'" :aria-invalid="state.errorCode === 'ANSWER_INVALID'" :aria-describedby="statusId" />
        <button type="button" class="sl-refresh" :disabled="busy" aria-label="换一张验证码" @click="refresh">↻</button></div>
      <div v-if="slider || selection" class="sl-toolbar">
        <button type="button" class="sl-refresh sl-slider-refresh" :disabled="busy" aria-label="换一题" title="换一题" @click="refresh">↻</button>
        <div :id="statusId" class="sl-message" role="status" aria-live="polite">
          {{ busy ? (state.status === 'verifying' ? '正在校验…' : '正在换一题…') : state.message }}
        </div>
        <span class="sl-credits">星梦科技</span>
      </div>
      <div v-else :id="statusId" class="sl-message" role="status" aria-live="polite">{{ state.message }}</div>
      <button v-if="!slider" type="submit" class="sl-submit" :disabled="!canSubmit">{{ state.status === 'verifying' ? '正在验证…' : gridChallenge ? '确认选择' : clickChallenge ? '确认点选' : '确认验证' }}<span aria-hidden="true">↗</span></button>
    </form>
    <p v-if="!slider && !selection" class="sl-footer">星梦科技</p>
  </section>
</template>
