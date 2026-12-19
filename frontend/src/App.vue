<script setup>
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { Network, Sparkles } from '@lucide/vue';
import { api } from './api';
import Chat from './Chat.vue';
import './campus.css';
const user = ref(null),
  chat = ref(false),
  startScene = ref('孵化问答'),
  error = ref(''),
  router = useRouter();
async function loadUser() {
  try {
    user.value = await api('/auth/me');
  } catch (e) {
    if (e.status === 401) user.value = null;
    else error.value = e.message;
  }
}
async function logout() {
  try {
    await api('/auth/logout', { method: 'POST' });
    user.value = null;
    chat.value = false;
    await router.push('/');
  } catch (e) {
    error.value = e.message;
  }
}
function openChat(scene = '孵化问答') {
  if (!user.value) {
    router.push('/login');
    return;
  }
  startScene.value = scene;
  chat.value = true;
}
onMounted(loadUser);
</script>
<template>
  <header class="mast">
    <RouterLink class="brand" to="/">
      <Network :size="28" />
      珞珈产学研孵化平台
    </RouterLink>
    <nav>
      <RouterLink to="/">综合门户</RouterLink>
      <RouterLink to="/workspace/dashboard">协同工作台</RouterLink>
      <button @click="openChat()">
        <Sparkles :size="16" />
        园区智能助手
      </button>
    </nav>
    <div class="account">
      <button v-if="user" @click="logout">{{ user.name }} · 退出</button>
      <RouterLink v-else class="primary" to="/login">登录平台</RouterLink>
    </div>
  </header>
  <div v-if="error" class="notice error" role="alert">
    {{ error }}
    <button @click="error = ''">关闭</button>
  </div>
  <RouterView :user="user" @authenticated="loadUser" @chat="openChat" />
  <Chat v-if="user" :key="user.id" v-show="chat" :scene="startScene" @close="chat = false" />
</template>
