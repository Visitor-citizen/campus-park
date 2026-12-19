<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import {
  Building2,
  Landmark,
  ShieldCheck,
  Network,
  FlaskConical,
  ArrowUpRight,
  Search,
} from '@lucide/vue';
import { roleNames, roleDescriptions } from './navigation';
import { label, title } from './ui';
import { api } from './api';
import Detail from './Detail.vue';
const props = defineProps({ user: Object });
const emit = defineEmits(['chat', 'authenticated']);
const data = ref(null),
  failure = ref(''),
  q = ref(''),
  selected = ref(null),
  router = useRouter(),
  route = useRoute();
const icons = {
  park: Landmark,
  enterprise: Building2,
  system: ShieldCheck,
  provider: Network,
  university: FlaskConical,
};
const groups = {
  achievements: '最新科技成果',
  demands: '企业技术需求',
  catalog: '服务超市',
  policies: '政策快讯',
  activities: '活动预告',
};
const metric = {
  incubating: ['在孵企业', '家'],
  transferable: ['可转化成果', '项'],
  transactionAmount: ['技术交易额', '元'],
  policySuccessRate: ['政策申报通过率', '%'],
};
let timer;
async function load() {
  try {
    data.value = await api('/portal');
    failure.value = '';
  } catch (e) {
    failure.value = e.message;
  }
}
const filtered = computed(() =>
  Object.fromEntries(
    Object.keys(groups).map((k) => [
      k,
      (data.value?.[k] || []).filter((r) =>
        [r.title, r.name, r.summary, r.description, r.field, r.category]
          .join(' ')
          .toLowerCase()
          .includes(q.value.trim().toLowerCase()),
      ),
    ]),
  ),
);
async function enter(role) {
  if (!props.user) {
    router.push({ path: '/login', query: { role } });
    return;
  }
  try {
    if (props.user.role !== role) {
      await api('/platform/switchRole', { method: 'POST', body: { role } });
      emit('authenticated');
    }
    router.push('/workspace/dashboard');
  } catch (e) {
    if (e.status === 403) router.push({ path: '/login', query: { role } });
    else failure.value = e.message;
  }
}
onMounted(() => {
  load();
  timer = setInterval(load, 30000);
});
onBeforeUnmount(() => clearInterval(timer));
</script>
<template>
  <div v-if="route.query.missing" class="notice">该页面不存在，已返回综合门户。</div>
  <div class="statband">
    <div v-for="([name, unit], k) in metric" :key="k">
      <strong>{{ data?.[k]?.toLocaleString() ?? '—' }}</strong>
      {{ unit }}
      <small>{{ name }}</small>
    </div>
  </div>
  <main class="wrap">
    <section class="hero">
      <div>
        <h1>企业按需点单，园区一站式供给</h1>
        <p>连接园区企业、高校科研团队与专业服务机构，协同办理企业孵化、科技成果转化和政策申报。</p>
      </div>
      <button class="primary" @click="enter('enterprise')">企业入驻与认证 ↗</button>
    </section>
    <div class="roles">
      <button v-for="(name, role) in roleNames" :key="role" @click="enter(role)">
        <component :is="icons[role]" :size="24" />
        <b>{{ name }}</b>
        <small>{{ roleDescriptions[role] }}</small>
        <span>
          进入工作台
          <ArrowUpRight :size="14" />
        </span>
      </button>
    </div>
    <div class="subhead">
      <h2>成果与服务目录</h2>
      <label class="search">
        <Search :size="16" />
        <input v-model="q" type="search" placeholder="搜索成果、技术需求、服务或政策" />
      </label>
    </div>
    <div v-if="failure" class="notice error" role="alert">
      {{ failure }}
      <button @click="load">重新加载</button>
    </div>
    <p v-if="!data && !failure">正在加载园区数据…</p>
    <div class="portal-grid">
      <section v-for="(name, k) in groups" :key="k" class="panel">
        <h3>
          {{ name }}
          <small>{{ filtered[k].length }}</small>
        </h3>
        <button
          class="entryline"
          v-for="r in filtered[k]"
          :key="r.id"
          @click="selected = { group: k, row: r }"
        >
          <b>{{ title(r, k) }}</b>
          <small>
            {{ r.teamName || r.field || r.provider || r.level || r.location }} ·
            {{ r.maturity || r.category || r.status }}
          </small>
        </button>
        <div v-if="!filtered[k].length" class="empty">暂无匹配记录</div>
      </section>
      <section class="panel suggestions">
        <h3>AI 场景咨询</h3>
        <button
          v-for="s in ['成果匹配', '政策匹配', '转化方案']"
          :key="s"
          class="entryline"
          @click="emit('chat', s)"
        >
          {{ s }} ↗
        </button>
      </section>
    </div>
  </main>
  <div v-if="selected" class="overlay" @click.self="selected = null">
    <section class="dialog" role="dialog" aria-modal="true">
      <header>
        <h2>{{ title(selected.row, selected.group) }}</h2>
        <button @click="selected = null" aria-label="关闭">✕</button>
      </header>
      <Detail :row="selected.row" />
      <RouterLink
        class="primary"
        :to="'/workspace/' + (selected.group === 'catalog' ? 'services' : selected.group)"
      >
        进入业务工作台
      </RouterLink>
    </section>
  </div>
</template>
