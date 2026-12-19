<script setup>
import { ref, watch } from 'vue';
import { api } from './api';
import { readFile } from './ui';
const props = defineProps({ scene: String }),
  emit = defineEmits(['close']);
const scenes = ['孵化问答', '成果匹配', '政策匹配', '需求解析', '专利分析', '转化方案', '科技金融'];
const scene = ref(props.scene),
  question = ref(''),
  messages = ref([]),
  attachments = ref([]),
  busy = ref(false),
  error = ref('');
async function upload(e) {
  busy.value = true;
  error.value = '';
  try {
    for (const file of e.target.files) {
      if (attachments.value.length >= 6 || file.size > 15 * 1024 * 1024 || !file.size)
        throw Error('最多 6 个附件，每个文件须为非空且不超过 15 MB');
      attachments.value.push(
        await api('/ai/attachments', {
          method: 'POST',
          body: { fileName: file.name, contentBase64: await readFile(file) },
        }),
      );
    }
  } catch (ex) {
    error.value = ex.message;
  } finally {
    busy.value = false;
    e.target.value = '';
  }
}
async function remove(id) {
  try {
    await api('/ai/attachments/' + id, { method: 'DELETE' });
    attachments.value = attachments.value.filter((f) => f.id !== id);
  } catch (e) {
    error.value = e.message;
  }
}
async function send() {
  if (busy.value || (!question.value.trim() && !attachments.value.length)) return;
  busy.value = true;
  error.value = '';
  const content = question.value.trim(),
    ids = attachments.value.map((f) => f.id),
    history = messages.value.slice(-14).map(({ role, content }) => ({ role, content }));
  try {
    const result = await api('/ai/chat', {
      method: 'POST',
      body: {
        scene: scene.value,
        messages: [...history, { role: 'user', content }],
        attachmentIds: ids,
      },
    });
    messages.value.push(
      { role: 'user', content, files: [...attachments.value] },
      { role: 'assistant', content: result.text },
    );
    question.value = '';
    attachments.value = [];
  } catch (e) {
    error.value = e.message;
  } finally {
    busy.value = false;
  }
}
watch(
  () => props.scene,
  (value) => {
    scene.value = value;
  },
);
</script>
<template>
  <div class="overlay">
    <section class="dialog" role="dialog" aria-modal="true">
      <header>
        <h2>园区智能助手</h2>
        <button aria-label="关闭" :disabled="busy" @click="emit('close')">✕</button>
      </header>
      <label>
        咨询场景
        <select v-model="scene" :disabled="busy">
          <option v-for="s in scenes" :key="s">{{ s }}</option>
        </select>
      </label>
      <div class="chatlog" aria-live="polite">
        <article v-for="(m, i) in messages" :key="i">
          <b>{{ m.role === 'user' ? '我的问题' : '园区助手' }}</b>
          <p>{{ m.content }}</p>
          <a
            v-for="f in m.files"
            :key="f.id"
            :href="'/api/ai/attachments/' + f.id + '/file'"
            class="block text-sm text-emerald-800 underline"
            download
          >
            {{ f.fileName }} · 下载
          </a>
        </article>
      </div>
      <form @submit.prevent="send">
        <label>
          问题
          <textarea
            v-model="question"
            rows="4"
            maxlength="8000"
            placeholder="描述问题，或上传材料后提问"
          ></textarea>
        </label>
        <label>
          参考附件
          <input
            type="file"
            multiple
            accept=".txt,.md,.csv,.json,.docx,.pdf,.xls,.xlsx,.png,.jpg,.jpeg,.webp"
            @change="upload"
            :disabled="busy"
          />
        </label>
        <div v-for="f in attachments" :key="f.id">
          <a :href="'/api/ai/attachments/' + f.id + '/file'" download>{{ f.fileName }}</a>
          · {{ f.status }}
          <button type="button" :disabled="busy" @click="remove(f.id)">移除</button>
        </div>
        <p class="hint">将发送当前会话、参考附件及授权范围内的园区资料至配置的模型网关。</p>
        <p class="error" v-if="error" role="alert">{{ error }}</p>
        <button class="primary" :disabled="busy || (!question.trim() && !attachments.length)">
          {{ busy ? '正在处理…' : '发送问题' }}
        </button>
      </form>
    </section>
  </div>
</template>
