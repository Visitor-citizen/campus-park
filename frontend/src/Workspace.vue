<script setup>
import { computed, onMounted, onBeforeUnmount, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { RefreshCw, Bell, Search } from '@lucide/vue';
import { api } from './api';
import { roleNames, roleNav, roleHome } from './navigation';
import { sets, sections, title } from './ui';
import Detail from './Detail.vue';
import OperationForm from './OperationForm.vue';
import Boards from './Boards.vue';
const emit = defineEmits(['authenticated']);
const route = useRoute(),
  router = useRouter(),
  data = ref(null),
  failure = ref(''),
  success = ref(''),
  busy = ref(false),
  form = ref(null),
  detail = ref(null),
  filter = ref(''),
  q = ref(''),
  page = ref(1),
  aiReport = ref(null),
  analysisBusy = ref(false),
  analysisError = ref('');
const view = computed(() => route.params.view || 'dashboard'),
  role = computed(() => data.value?.currentUser.role);
const nav = computed(() => {
  const groups = (roleNav[role.value] || []).map((g) => ({ ...g, items: [...g.items] }));
  const additions = {
    enterprise: [['entries', '入驻申请']],
    park: [['space', '空间与预约']],
    system: [['policies', '政策管理']],
    provider: [['services', '服务目录']],
  };
  for (const [v, label] of additions[role.value] || []) groups[1].items.push({ label, view: v });
  return groups;
});
const allMenu = computed(() => nav.value.flatMap((g) => g.items));
const active = computed(() => allMenu.value.find((n) => n.view === view.value));
const collections = computed(() => sections[view.value] || []);
const tab = ref('');
const group = computed(() => (collections.value.includes(tab.value) ? tab.value : collections.value[0]));
const visible = computed(() =>
  (data.value?.[group.value] || []).filter(
    (r) =>
      (!filter.value || r.status === filter.value) &&
      JSON.stringify(r).toLowerCase().includes(q.value.trim().toLowerCase()),
  ),
);
const states = computed(() => [
  ...new Set((data.value?.[group.value] || []).map((r) => r.status).filter(Boolean)),
]);
const maxPage = computed(() => Math.max(1, Math.ceil(visible.value.length / 12)));
const pageItems = computed(() => visible.value.slice((page.value - 1) * 12, page.value * 12));
const creation = computed(() =>
  (data.value?.operations || []).filter((op) => op.view === view.value && !op.collection),
);
const unread = computed(() => data.value?.notifications.filter((x) => !x.isRead).length || 0);
let timer;
async function load(silent = false) {
  if (busy.value) return;
  busy.value = true;
  try {
    data.value = await api('/workspace');
    failure.value = '';
    if (detail.value?.row) {
      const fresh = data.value[detail.value.group]?.find((r) => r.id === detail.value.row.id);
      if (fresh) detail.value.row = fresh;
    }
  } catch (e) {
    if (e.status === 401) router.replace('/login');
    else failure.value = e.message;
  } finally {
    busy.value = false;
  }
}
function detailOf(k, r) {
  detail.value = { group: k, row: r };
  aiReport.value = null;
  analysisError.value = '';
}
function openForm(op, row = null) {
  if (!row && op.action === 'submitEntry')
    row = data.value.entries.find((e) => ['草稿', '待补正'].includes(e.status));
  if (!row && op.action === 'updateEnterprise') row = data.value.enterprises[0];
  form.value = { operation: op, record: row };
}
function allowedActions(k, r) {
  return data.value.operations.filter((op) => {
    if (op.collection !== k || (op.states.length && !op.states.includes(r.status))) return false;
    if (op.action === 'requestInvoice') return r.invoiceStatus === '未申请';
    if (op.action === 'completeInvoice') return r.invoiceStatus === '开票中';
    if (op.action === 'bookSpace') return ['共享工位', '会议室', '路演厅'].includes(r.type);
    if (op.action === 'cancelOrder' && role.value !== 'park')
      return ['待派单', '待接单', '待报价', '待确认'].includes(r.status);
    return true;
  });
}
async function saved() {
  success.value = form.value.operation.title + '成功';
  form.value = null;
  await load();
}
async function switchRole(role) {
  try {
    await api('/platform/switchRole', { method: 'POST', body: { role } });
    emit('authenticated');
    detail.value = null;
    form.value = null;
    await router.push('/workspace/dashboard');
    await load();
  } catch (e) {
    failure.value = e.message;
  }
}
async function mark() {
  try {
    await api('/platform/markNotificationsRead', { method: 'POST' });
    await load();
  } catch (e) {
    failure.value = e.message;
  }
}
async function evaluate() {
  analysisBusy.value = true;
  analysisError.value = '';
  try {
    aiReport.value = await api('/ai/achievements/' + detail.value.row.id + '/evaluation', {
      method: 'POST',
    });
  } catch (e) {
    analysisError.value = e.message;
  } finally {
    analysisBusy.value = false;
  }
}
function policyScore(r) {
  const industry = data.value.enterprises[0]?.industry;
  return r.industries === '全行业' || (industry && r.industries.includes(industry)) ? 92 : 68;
}
function matches(demand) {
  const tags = (demand.tags || '')
    .split(/[,，]/)
    .map((x) => x.trim())
    .filter(Boolean);
  return data.value.achievements
    .filter(
      (a) =>
        a.status === '可转化' &&
        (a.field.includes(demand.field) ||
          demand.field.includes(a.field) ||
          tags.some((t) => (a.title + a.summary).includes(t))),
    )
    .slice(0, 2);
}
function related(k, r) {
  return ['orderEvents', 'orderMessages', 'deliverables', 'reviews']
    .map((g) => ({ group: g, rows: (data.value[g] || []).filter((x) => x.orderId === r.id) }))
    .filter((x) => x.rows.length);
}
watch([view, group], () => {
  q.value = '';
  filter.value = '';
  page.value = 1;
  detail.value = null;
  form.value = null;
  success.value = '';
});
watch([q, filter], () => {
  page.value = 1;
});
watch(maxPage, (n) => {
  page.value = Math.min(page.value, n);
});
onMounted(() => {
  load();
  timer = setInterval(() => load(true), 30000);
});
onBeforeUnmount(() => clearInterval(timer));
</script>
<template>
  <div v-if="!data" class="wrap">
    <p v-if="!failure">正在读取工作台…</p>
    <div v-else class="notice error">
      {{ failure }}
      <button @click="load">重试</button>
    </div>
  </div>
  <div v-else class="shell">
    <aside>
      <small>{{ roleNames[role] }}</small>
      <strong>{{ roleHome[role] }}</strong>
      <label v-if="data.availableRoles.length > 1">
        切换工作身份
        <select :value="role" @change="switchRole($event.target.value)">
          <option v-for="r in data.availableRoles" :key="r" :value="r">{{ roleNames[r] }}</option>
        </select>
      </label>
      <div v-for="grp in nav" :key="grp.label" class="navgroup">
        <span>{{ grp.label }}</span>
        <RouterLink
          v-for="n in grp.items"
          :key="n.view"
          :class="{ current: n.view === view }"
          :to="'/workspace/' + n.view"
        >
          {{ n.label }}
        </RouterLink>
      </div>
    </aside>
    <main class="work">
      <div class="tools">
        <RouterLink to="/">综合门户</RouterLink>
        / {{ active?.label || '业务中心' }}
        <div class="actions">
          <button @click="detail = { group: 'notifications' }">
            <Bell :size="15" />
            通知 {{ unread }}
          </button>
          <button @click="load" :disabled="busy">
            <RefreshCw :size="15" />
            刷新
          </button>
        </div>
      </div>
      <p v-if="failure" role="alert" class="notice error">{{ failure }}</p>
      <p v-if="success" role="status" class="notice">
        {{ success }}
        <button @click="success = ''">关闭</button>
      </p>
      <section v-if="!active" class="panel empty">
        当前角色未开放此栏目。
        <RouterLink to="/workspace/dashboard">返回工作台</RouterLink>
      </section>
      <Boards
        v-else-if="['dashboard', 'data', 'flows'].includes(view)"
        :data="data"
        :view="view"
        :allowed="allMenu"
        @detail="detailOf"
      />
      <template v-else>
        <div class="subhead">
          <h1>{{ active.label }}</h1>
          <div class="actions">
            <button v-for="op in creation" :key="op.action" class="primary" @click="openForm(op)">
              {{ op.title }}
            </button>
          </div>
        </div>
        <div class="tabs">
          <button v-for="k in collections" :key="k" :class="{ current: k === group }" @click="tab = k">
            {{ sets[k] }}
            <small>{{ data[k]?.length }}</small>
          </button>
        </div>
        <div class="row-tools">
          <label class="search">
            <Search :size="16" />
            <input v-model="q" type="search" placeholder="搜索当前列表" />
          </label>
          <select v-if="states.length" v-model="filter" aria-label="按状态筛选">
            <option value="">全部状态</option>
            <option v-for="v in states" :key="v">{{ v }}</option>
          </select>
        </div>
        <div class="panel">
          <article v-for="r in pageItems" :key="r.id" class="record">
            <button class="record-title" @click="detailOf(group, r)">
              <small>
                {{ sets[group] }} #{{ r.id }}
                <em v-if="r.status">{{ r.status }}</em>
              </small>
              <b>{{ title(r, group, data) }}</b>
              <small v-if="group === 'policies' && role === 'enterprise'">
                行业匹配度 {{ policyScore(r) }}%
              </small>
              <span>
                {{
                  r.description ||
                  r.summary ||
                  r.requirement ||
                  r.materials ||
                  r.spaceNeed ||
                  r.nextAction ||
                  r.location ||
                  r.provider ||
                  r.industry ||
                  r.stage ||
                  r.configValue ||
                  r.content ||
                  ''
                }}
              </span>
            </button>
            <div class="actions">
              <button class="textbtn" @click="detailOf(group, r)">详情</button>
              <button
                v-for="op in allowedActions(group, r).slice(0, 2)"
                :key="op.action"
                class="secondary small"
                @click="openForm(op, r)"
              >
                {{ op.title }}
              </button>
            </div>
          </article>
          <p v-if="!pageItems.length" class="empty">暂无匹配记录</p>
        </div>
        <div v-if="maxPage > 1" class="pager">
          <button :disabled="page === 1" @click="page--">上一页</button>
          {{ page }} / {{ maxPage }}
          <button :disabled="page === maxPage" @click="page++">下一页</button>
        </div>
      </template>
    </main>
  </div>
  <div v-if="detail && !form" class="overlay" @click.self="detail = null">
    <section class="dialog" role="dialog" aria-modal="true">
      <header>
        <h2>{{ detail.row ? title(detail.row, detail.group, data) : '通知中心' }}</h2>
        <button @click="detail = null" aria-label="关闭">✕</button>
      </header>
      <template v-if="detail.row">
        <Detail :row="detail.row" :data="data" />
        <section v-if="detail.group === 'demands'" class="my-4 rounded-md bg-emerald-50 p-4">
          <h3 class="mb-2 text-sm font-semibold">领域及技术标签匹配成果</h3>
          <button
            v-for="a in matches(detail.row)"
            :key="a.id"
            class="block py-1 text-left text-sm text-emerald-800 underline"
            @click="detailOf('achievements', a)"
          >
            {{ a.title }}
          </button>
          <p v-if="!matches(detail.row).length" class="text-sm">暂无匹配成果</p>
        </section>
        <div class="actions">
          <button
            v-for="op in allowedActions(detail.group, detail.row)"
            :key="op.action"
            class="secondary"
            @click="openForm(op, detail.row)"
          >
            {{ op.title }}
          </button>
          <button
            v-if="
              ['policies', 'configs'].includes(detail.group) &&
              creation.some((o) => ['savePolicy', 'updateConfig'].includes(o.action))
            "
            class="secondary"
            @click="
              openForm(
                creation.find((o) => ['savePolicy', 'updateConfig'].includes(o.action)),
                detail.row,
              )
            "
          >
            编辑
          </button>
          <a
            v-if="['resources', 'deliverables'].includes(detail.group)"
            class="primary"
            :href="'/api/platform/' + detail.group + '/' + detail.row.id + '/file'"
            download
          >
            下载文件
          </a>
          <button
            v-if="detail.group === 'achievements'"
            class="secondary"
            @click="evaluate"
            :disabled="analysisBusy"
          >
            AI 成果评估
          </button>
        </div>
        <p v-if="analysisError" class="error">{{ analysisError }}</p>
        <Detail v-if="aiReport" :row="aiReport" />
        <section
          v-for="rel in detail.group === 'orders' ? related(detail.group, detail.row) : []"
          :key="rel.group"
          class="related"
        >
          <h3>{{ sets[rel.group] }}</h3>
          <div v-for="r in rel.rows" :key="r.id">
            <b>{{ r.title || r.senderRole || r.rating + ' 星' }}</b>
            {{ r.description || r.content || r.note }}
            <a
              v-if="rel.group === 'deliverables'"
              :href="'/api/platform/deliverables/' + r.id + '/file'"
            >
              下载 {{ r.fileName }}
            </a>
          </div>
        </section>
      </template>
      <template v-else>
        <button class="secondary" @click="mark">全部标为已读</button>
        <div class="entryline" v-for="n in data.notifications" :key="n.id">
          <b>{{ n.isRead ? '' : '● ' }}{{ n.title }}</b>
          <small>{{ n.content }}</small>
          <RouterLink :to="n.link" @click="detail = null">进入业务</RouterLink>
        </div>
        <p v-if="!data.notifications.length">暂无通知</p>
      </template>
    </section>
  </div>
  <OperationForm
    v-if="form"
    :operation="form.operation"
    :record="form.record"
    :data="data"
    @close="form = null"
    @saved="saved"
  />
</template>
