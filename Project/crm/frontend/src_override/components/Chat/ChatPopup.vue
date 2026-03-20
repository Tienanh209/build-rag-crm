<script setup>
import { ref, watch, nextTick, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useChatStore } from '@/stores/chat'
import { useUserStore } from '@/stores/user'
import { sessionStore } from '@/stores/session'

const emit  = defineEmits(['close'])
const router = useRouter()

const chatStore = useChatStore()
const userStore = useUserStore()

// ── State ─────────────────────────────────────────────────────────────────────
const messages    = ref([])
const isStreaming  = ref(false)
const inputText    = ref('')
const chatEnd      = ref(null)
const inputRef     = ref(null)
const showHistory  = ref(false)
let   abortCtrl    = null
let   msgCounter   = 0

const uid = () => `msg-${Date.now()}-${++msgCounter}`

const getCsrf = () =>
  window.csrf_token ||
  document.cookie.match(/X-Frappe-CSRF-Token=([^;]+)/)?.[1] || ''

const STREAM_URL = '/api/method/crm.api.chat_api.chat_stream'

// ── Load conversations on mount ───────────────────────────────────────────────
onMounted(async () => {
  showHistory.value = false

  await chatStore.loadConversations()
  if (chatStore.conversations.length && !chatStore.currentConversationId) {
    chatStore.switchConversation(chatStore.conversations[0].id)
  }
  nextTick(() => inputRef.value?.focus())

  document.addEventListener('keydown', onKeydown)
  document.addEventListener('click', closeMenu)
})

// ── Switch conversation ───────────────────────────────────────────────────────
watch(() => chatStore.currentConversationId, async (id) => {
  abortCtrl?.abort()
  if (!id) { messages.value = []; return }
  const history = await chatStore.getHistory(id)
  messages.value = history
  nextTick(() => chatEnd.value?.scrollIntoView())
})

// ── Send ──────────────────────────────────────────────────────────────────────
const handleSend = async () => {
  const text = inputText.value.trim()
  if (!text || isStreaming.value) return
  inputText.value = ''

  if (!chatStore.currentConversationId) {
    await chatStore.createConversation()
  }

  messages.value = [...messages.value, { id: uid(), role: 'user', content: text }]
  const assistantId = uid()
  messages.value = [...messages.value, { id: assistantId, role: 'assistant', content: '' }]
  scrollBottom()

  isStreaming.value = true
  abortCtrl = new AbortController()

  try {
    const historyToSend = messages.value
      .filter(m => m.role !== 'assistant' || m.content)
      .map(m => ({ role: m.role, content: m.content }))

    const resp = await fetch(STREAM_URL, {
      method: 'POST',
      signal: abortCtrl.signal,
      headers: {
        'X-Frappe-CSRF-Token': getCsrf(),
      },
      body: new URLSearchParams({
        conversation_id: chatStore.currentConversationId ?? '',
        messages: JSON.stringify(historyToSend),
      }),
    })

    if (!resp.ok) {
      const errText = await resp.text()
      throw new Error(`${resp.status}: ${errText}`)
    }

    const data = await resp.json()
    const reply = data.message ?? data.reply ?? ''

    messages.value = messages.value.map(m =>
      m.id === assistantId ? { ...m, content: reply } : m
    )
    scrollBottom()

  } catch (err) {
    if (err.name !== 'AbortError') {
      messages.value = messages.value.map(m =>
        m.id === assistantId
          ? { ...m, content: '⚠️ Error: ' + err.message }
          : m
      )
    }
  } finally {
    isStreaming.value = false
    abortCtrl = null
    nextTick(() => inputRef.value?.focus())
  }
}

const newChat = async () => {
  abortCtrl?.abort()
  messages.value = []
  await chatStore.createConversation()
}

const selectConversation = (id) => chatStore.switchConversation(id)

const expandToFullPage = () => {
  const route = router.resolve({ name: 'ChatAI' })
  window.open(route.href, '_blank')
  emit('close')
}

const scrollBottom = () =>
  nextTick(() => chatEnd.value?.scrollIntoView({ behavior: 'smooth' }))

const fmt = (text) => {
  if (!text) return ''
  return text
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/g, '<em>$1</em>')
    .replace(/`(.*?)`/g, '<code>$1</code>')
    .replace(/\n/g, '<br>')
}

const userInitial = computed(() => {
  const name = userStore.userName || sessionStore().user || '?'
  return name[0].toUpperCase()
})

// ── Conversation context menu ─────────────────────────────────────────────────
const menuOpenId  = ref(null)
const renamingId  = ref(null)
const renameText  = ref('')
const renameInput = ref(null)

// ── Delete confirmation ───────────────────────────────────────────────────────
const deleteConfirmId = ref(null)   // holds the conv.id pending confirmation

const openMenu = (e, id) => {
  e.stopPropagation()
  menuOpenId.value = menuOpenId.value === id ? null : id
}

const startRename = (conv) => {
  menuOpenId.value = null
  renamingId.value = conv.id
  renameText.value = conv.name
  nextTick(() => renameInput.value?.[0]?.focus())
}

const commitRename = async (id) => {
  if (renameText.value.trim()) {
    await chatStore.renameConversation(id, renameText.value.trim())
  }
  renamingId.value = null
}

// user clicks Delete → close dropdown, show confirm dialog
const requestDelete = (id) => {
  menuOpenId.value = null
  deleteConfirmId.value = id
}

//  user confirms → actually delete
const confirmDelete = async () => {
  const id = deleteConfirmId.value
  deleteConfirmId.value = null
  await chatStore.deleteConversation(id)
}

//  user cancels → dismiss dialog
const cancelDelete = () => {
  deleteConfirmId.value = null
}

const onKeydown = (e) => {
  if (e.key === 'Escape') {
    // If confirm dialog is open, close it first; otherwise close the popup
    if (deleteConfirmId.value) {
      cancelDelete()
    } else {
      emit('close')
    }
  }
}
const closeMenu = () => { menuOpenId.value = null }

onUnmounted(() => {
  document.removeEventListener('keydown', onKeydown)
  document.removeEventListener('click', closeMenu)
})
</script>

<template>
  <!-- Backdrop -->
  <div class="chat-popup-backdrop" @click.self="$emit('close')">

    <!-- Popup container -->
    <div class="chat-popup">

      <!-- LEFT: History panel -->
      <Transition name="history-slide">
        <div v-if="showHistory" class="chat-popup-history">
          <div class="chat-popup-history__header">
            <span>History</span>
          </div>

          <button class="chat-popup-new-btn" @click="newChat">
            + New Chat
          </button>

          <div class="chat-popup-conv-list">
            <div
              v-for="conv in chatStore.conversations"
              :key="conv.id"
              class="chat-popup-conv-item"
              :class="{ 'chat-popup-conv-item--active': conv.id === chatStore.currentConversationId }"
              @click="selectConversation(conv.id)"
            >
              <!-- Rename input mode -->
              <input
                v-if="renamingId === conv.id"
                ref="renameInput"
                v-model="renameText"
                class="chat-popup-conv-rename"
                @keydown.enter.prevent="commitRename(conv.id)"
                @keydown.escape.prevent="renamingId = null"
                @blur="commitRename(conv.id)"
                @click.stop
              />

              <!-- Normal display mode -->
              <template v-else>
                <span class="chat-popup-conv-item__name">{{ conv.name }}</span>

                <!-- ⋮ button -->
                <button
                  class="chat-popup-conv-item__menu-btn"
                  @click="openMenu($event, conv.id)"
                  title="Options"
                >⋮</button>

                <!-- Dropdown -->
                <div
                  v-if="menuOpenId === conv.id"
                  class="chat-popup-conv-menu"
                  @click.stop
                >
                  <button @click="startRename(conv)">Rename</button>
                  <button
                    class="chat-popup-conv-menu__delete"
                    @click.stop="requestDelete(conv.id)"
                  >Delete</button>
                </div>
              </template>
            </div>

            <div v-if="!chatStore.conversations.length" class="chat-popup-conv-empty">
              No conversations yet
            </div>
          </div>
        </div>
      </Transition>

      <!-- RIGHT: Chat panel -->
      <div class="chat-popup-main">

        <!-- Header -->
        <div class="chat-popup-header">
          <button class="chat-popup-header__btn" @click="showHistory = !showHistory" title="Toggle history">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none"
              stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <line x1="3" y1="6"  x2="21" y2="6"/>
              <line x1="3" y1="12" x2="21" y2="12"/>
              <line x1="3" y1="18" x2="21" y2="18"/>
            </svg>
          </button>

          <span class="chat-popup-header__title">Chatbot</span>

          <div class="chat-popup-header__actions">
            <button class="chat-popup-header__btn" @click="expandToFullPage" title="Open full page">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none"
                stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <polyline points="15 3 21 3 21 9"/>
                <polyline points="9 21 3 21 3 15"/>
                <line x1="21" y1="3" x2="14" y2="10"/>
                <line x1="3"  y1="21" x2="10" y2="14"/>
              </svg>
            </button>
            <button class="chat-popup-header__btn" @click="$emit('close')" title="Close">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none"
                stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <line x1="18" y1="6"  x2="6"  y2="18"/>
                <line x1="6"  y1="6"  x2="18" y2="18"/>
              </svg>
            </button>
          </div>
        </div>

        <!-- Messages -->
        <div class="chat-popup-messages">
          <div v-if="messages.length === 0 && !isStreaming" class="chat-popup-empty">
            <p>Hello! How can I help?</p>
          </div>

          <div
            v-for="msg in messages"
            :key="msg.id"
            class="chat-popup-msg"
            :class="`chat-popup-msg--${msg.role}`"
          >
            <div class="chat-popup-bubble" :class="`chat-popup-bubble--${msg.role}`">
              <span v-if="msg.content" v-html="fmt(msg.content)" />
              <span v-else class="chat-popup-typing">
                <span></span><span></span><span></span>
              </span>
            </div>
          </div>

          <div ref="chatEnd" />
        </div>

        <!-- Input bar -->
        <div class="chat-popup-inputbar">
          <input
            ref="inputRef"
            v-model="inputText"
            class="chat-popup-input"
            placeholder="Type a message..."
            :disabled="isStreaming"
            @keydown.enter.exact.prevent="handleSend"
          />
          <button
            class="chat-popup-send"
            :disabled="!inputText.trim() || isStreaming"
            @click="handleSend"
          >
            Send
          </button>
        </div>

      </div>
    </div>

    <!-- ── Delete confirmation dialog ──────────────────────────────────────────── -->
    <Transition name="modal-fade">
      <div
        v-if="deleteConfirmId"
        class="modal-overlay"
        @click.self="cancelDelete"
      >
        <div class="modal-box">
          <div class="modal-box__icon">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none"
              stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <polyline points="3 6 5 6 21 6"/>
              <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>
              <path d="M10 11v6M14 11v6"/>
            </svg>
          </div>
          <h3>Delete conversation?</h3>
          <p>This conversation and all its messages will be permanently removed.</p>
          <div class="modal-box__actions">
            <button class="modal-btn modal-btn--cancel" @click="cancelDelete">Cancel</button>
            <button class="modal-btn modal-btn--delete" @click="confirmDelete">Delete</button>
          </div>
        </div>
      </div>
    </Transition>
  </div>
</template>
