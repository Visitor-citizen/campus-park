<script setup>
import { computed, ref } from 'vue';
import { api } from './api';
import { label, readFile, relation, title } from './ui';
import Detail from './Detail.vue';
const props = defineProps({ operation: Object, record: Object, data: Object });
const emit = defineEmits(['close', 'saved']);
const op = props.operation,
  definition = op.schema,
  values = ref({}),
  attachment = ref(null),
  busy = ref(false),
  aiBusy = ref(false),
  err = ref(''),
  analysis = ref(null);
const hidden = ['fileName', 'contentType', 'contentBase64'];
const isFile = !!definition.properties.contentBase64;
function spec(raw) {
  return raw.anyOf?.find((x) => x.type !== 'null') || raw;
}
function localDate(v) {
  const d = new Date(v);
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}
for (const [k, raw] of Object.entries(definition.properties)) {
  const d = spec(raw),
    source = props.record?.[k];
  if (op.collection && k === op.key) values.value[k] = props.record.id;
  else if (
    source != null &&
    ['savePolicy', 'updateEnterprise', 'updateConfig', 'submitEntry'].includes(op.action)
  )
    values.value[k] = d.format === 'date-time' ? localDate(source) : source;
  else if (op.action === 'updateConfig' && props.record && ['key', 'value'].includes(k))
    values.value[k] = props.record[k === 'key' ? 'configKey' : 'configValue'];
  else if (k === 'confirm' || d.type === 'boolean') values.value[k] = false;
  else if (d.enum) values.value[k] = d.enum[0];
}
const fields = computed(() =>
  Object.entries(definition.properties)
    .filter(
      ([k]) =>
        !hidden.includes(k) &&
        !(op.collection && k === op.key) &&
        !(op.action === 'savePolicy' && k === 'id'),
    )
    .map(([k, v]) => ({ k, d: spec(v), required: definition.required?.includes(k) })),
);
function optionsFor(k) {
  return props.data[relation[k]] || [];
}
function textArea(k) {
  return [
    'materials',
    'content',
    'summary',
    'description',
    'requirement',
    'quoteNote',
    'note',
    'result',
    'message',
    'technicalIndicators',
    'spaceNeed',
    'nextAction',
    'comment',
  ].includes(k);
}
function chooseFile(e) {
  attachment.value = e.target.files[0] || null;
}
async function parse() {
  aiBusy.value = true;
  err.value = '';
  try {
    analysis.value = await api('/ai/parseDemand', {
      method: 'POST',
      body: {
        title: values.value.title,
        description: values.value.description,
        budget: Number(values.value.budget),
      },
    });
  } catch (e) {
    err.value = e.message;
  } finally {
    aiBusy.value = false;
  }
}
async function save() {
  if (busy.value) return;
  busy.value = true;
  err.value = '';
  try {
    const body = {};
    for (const [k, raw] of Object.entries(definition.properties)) {
      const v = values.value[k],
        d = spec(raw);
      if (v === undefined || v === null || v === '') continue;
      body[k] =
        d.type === 'integer' ? Number(v) : d.format === 'date-time' ? new Date(v).toISOString() : v;
    }
    if (isFile) {
      const file = attachment.value,
        limit = op.action === 'uploadResource' ? 10 : 20;
      if (!file || file.size === 0 || file.size > limit * 1024 * 1024)
        throw Error('请选择非空文件，最大 ' + limit + ' MB');
      Object.assign(body, {
        fileName: file.name,
        contentType: file.type || 'application/octet-stream',
        contentBase64: await readFile(file),
      });
    }
    await api('/platform/' + op.action, { method: 'POST', body });
    emit('saved');
  } catch (e) {
    err.value = e.message;
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <div class="overlay" @click.self="!busy && emit('close')">
    <form class="dialog" role="dialog" aria-modal="true" @submit.prevent="save">
      <header>
        <h2>{{ op.title }}</h2>
        <button type="button" aria-label="关闭" @click="emit('close')">✕</button>
      </header>
      <p v-if="record" class="hint">{{ title(record, op.collection, data) }}</p>
      <div class="form-grid">
        <label v-for="{ k, d, required } in fields" :key="k" :class="{ wide: textArea(k) }">
          {{ label(k) }}
          <span v-if="required" class="required">*</span>
          <select v-if="d.enum" v-model="values[k]" :required="required">
            <option v-for="opt in d.enum" :key="opt">{{ opt }}</option>
          </select>
          <select
            v-else-if="relation[k]"
            v-model="values[k]"
            :required="required || k === 'providerUserId'"
          >
            <option value="">{{ required || k === 'providerUserId' ? '请选择' : '可选' }}</option>
            <option v-for="r in optionsFor(k)" :key="r.id" :value="r.id">
              {{ title(r, relation[k], data) }}
            </option>
          </select>
          <input
            v-else-if="d.type === 'boolean' || k === 'confirm'"
            v-model="values[k]"
            type="checkbox"
            :required="k === 'confirm'"
          />
          <textarea
            v-else-if="textArea(k)"
            v-model="values[k]"
            rows="3"
            :required="required"
            :minlength="d.minLength"
            :maxlength="d.maxLength"
          />
          <input
            v-else
            v-model="values[k]"
            :type="
              d.type === 'integer' ? 'number' : d.format === 'date-time' ? 'datetime-local' : 'text'
            "
            :required="required"
            :min="d.minimum"
            :max="d.maximum"
            :minlength="d.minLength"
            :maxlength="d.maxLength"
          />
        </label>
        <label v-if="isFile" class="wide">
          附件
          <input type="file" required @change="chooseFile" />
        </label>
      </div>
      <template v-if="op.action === 'createDemand'">
        <button class="secondary" type="button" :disabled="aiBusy" @click="parse">
          AI 解析已填写的需求
        </button>
        <section v-if="analysis">
          <Detail :row="analysis" />
          <button
            type="button"
            class="textbtn"
            @click="
              values.field = analysis.field;
              values.tags = analysis.tags.join(',');
            "
          >
            采用领域和标签
          </button>
        </section>
      </template>
      <p v-if="err" class="error" role="alert">{{ err }}</p>
      <footer class="actions">
        <button type="button" class="secondary" @click="emit('close')">返回</button>
        <button class="primary" :disabled="busy">{{ busy ? '正在提交…' : '确认' + op.title }}</button>
      </footer>
    </form>
  </div>
</template>
