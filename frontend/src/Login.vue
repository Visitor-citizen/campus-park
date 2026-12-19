<script setup>
import { ref, onMounted } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import { api } from './api';
import { roleNames } from './navigation';
const emit = defineEmits(['authenticated']),
  router = useRouter(),
  route = useRoute();
const register = ref(false),
  username = ref(''),
  password = ref(''),
  name = ref(''),
  role = ref(
    ['enterprise', 'provider', 'university'].includes(route.query.role)
      ? route.query.role
      : 'enterprise',
  );
const error = ref(''),
  busy = ref(false),
  oauth = ref(false);
onMounted(async () => {
  try {
    oauth.value = (await api('/auth/options')).oauth;
  } catch (e) {
    error.value = e.message;
  }
});
async function send() {
  busy.value = true;
  error.value = '';
  try {
    await api(register.value ? '/auth/register' : '/auth/login', {
      method: 'POST',
      body: {
        username: username.value,
        password: password.value,
        ...(register.value ? { name: name.value, role: role.value } : {}),
      },
    });
    emit('authenticated');
    await router.replace('/workspace/dashboard');
  } catch (e) {
    error.value = e.message;
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <main class="auth">
    <form class="panel" @submit.prevent="send">
      <h1>{{ register ? '创建园区账号' : '登录园区工作台' }}</h1>
      <p v-if="route.query.role">当前入口 · {{ roleNames[route.query.role] }}</p>
      <label>
        账号
        <input v-model="username" autocomplete="username" required />
      </label>
      <label>
        密码
        <input
          v-model="password"
          type="password"
          :autocomplete="register ? 'new-password' : 'current-password'"
          required
        />
      </label>
      <template v-if="register">
        <label>
          姓名
          <input v-model="name" required />
        </label>
        <label>
          注册身份
          <select v-model="role">
            <option v-for="r in ['enterprise', 'provider', 'university']" :key="r" :value="r">
              {{ roleNames[r] }}
            </option>
          </select>
        </label>
      </template>
      <p class="error" v-if="error" role="alert">{{ error }}</p>
      <button class="primary" :disabled="busy">
        {{ busy ? '正在提交…' : register ? '创建账号' : '登录' }}
      </button>
      <a v-if="oauth" href="/api/auth/oauth" class="secondary">使用 Kimi 登录</a>
      <button
        type="button"
        class="textbtn"
        @click="
          register = !register;
          error = '';
        "
      >
        {{ register ? '已有账号，返回登录' : '注册企业、服务商或高校账号' }}
      </button>
    </form>
  </main>
</template>
