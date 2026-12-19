export const labels = {
  permission: '授权操作',
  id: '编号',
  status: '状态',
  name: '名称',
  role: '角色',
  title: '标题',
  account: '账号',
  username: '账号',
  activeRole: '角色',
  enterpriseId: '所属企业',
  enterpriseName: '企业名称',
  creditCode: '统一社会信用代码',
  legalPerson: '法人代表',
  contact: '联系人',
  phone: '联系电话',
  industry: '所属产业',
  stage: '阶段',
  teamSize: '团队人数',
  profileCompleteness: '档案完整度',
  growthScore: '成长评分',
  ipCount: '知识产权数量',
  serviceCount: '服务次数',
  financingRound: '融资轮次',
  annualRevenue: '年营收（元）',
  createdAt: '创建时间',
  updatedAt: '更新时间',
  spaceNeed: '空间需求',
  servicePackage: '服务套餐',
  saveDraft: '保存草稿',
  reviewerComment: '审核意见',
  comment: '审核意见',
  decision: '审核结果',
  spaceId: '空间',
  room: '房间',
  floor: '楼层',
  building: '楼宇',
  type: '类型',
  area: '面积（㎡）',
  capacity: '容纳人数',
  rent: '租金（元）',
  orientation: '朝向',
  amount: '金额（元）',
  endDate: '合同到期日',
  category: '分类',
  description: '说明',
  provider: '服务机构',
  price: '价格（元）',
  duration: '交付周期',
  stages: '适用阶段',
  serviceId: '服务项目',
  orderId: '服务订单',
  providerName: '服务机构',
  providerUserId: '承接服务商',
  requirement: '服务需求',
  progress: '交付进度（%）',
  quoteNote: '报价说明',
  deliveryDays: '交付天数',
  expectedDeliveryAt: '预计交付',
  deliveryNote: '交付说明',
  revisionNote: '整改意见',
  quotedAt: '报价时间',
  confirmedAt: '确认时间',
  note: '说明',
  content: '内容',
  rating: '评分（1–5）',
  reason: '取消原因',
  userId: '账号',
  senderUserId: '发送人',
  senderRole: '发言身份',
  uploaderUserId: '上传人',
  uploaderRole: '上传身份',
  fileName: '文件名',
  size: '文件大小（字节）',
  kind: '材料类型',
  purpose: '预约用途',
  startAt: '开始时间',
  endAt: '结束时间',
  level: '政策级别',
  deadline: '截止时间',
  maxAmount: '最高支持（元）',
  summary: '简介',
  conditions: '申报条件',
  industries: '适用行业',
  policyId: '政策',
  materials: '申报材料',
  result: '审核意见',
  field: '技术领域',
  budget: '项目预算（元）',
  tags: '技术标签',
  teamName: '团队名称',
  maturity: '技术成熟度',
  cooperation: '合作方式',
  technicalIndicators: '技术指标',
  ipStatus: '知识产权情况',
  score: '转化评分',
  views: '浏览次数',
  ownerUserId: '成果所有人',
  achievementId: '科研成果',
  demandId: '关联需求',
  managerName: '技术经理人',
  message: '合作意向',
  nextAction: '下一步计划',
  milestones: '项目里程碑',
  location: '活动地点',
  startsAt: '开始时间',
  registeredCount: '已报名人数',
  activityId: '活动',
  registrationId: '报名记录',
  dueDate: '应付日期',
  paymentReference: '转账流水',
  reference: '转账流水',
  paidAt: '支付时间',
  invoiceStatus: '开票状态',
  scope: '可见范围',
  downloads: '下载次数',
  action: '操作',
  module: '模块',
  entityId: '业务编号',
  detail: '详情',
  key: '配置键',
  value: '配置值',
  confirm: '确认变更',
  configKey: '配置项',
  configValue: '配置值',
  organizationName: '所属机构',
  scene: '场景',
  input: '提问',
  output: '回复',
  contentBase64: '选择文件',
  link: '业务入口',
  targetRole: '接收身份',
  isRead: '已读',
  technologyScore: '技术评分',
  marketScore: '市场评分',
  transformationScore: '转化评分',
  risks: '风险',
  recommendation: '建议',
  analysis: '分析',
  suggestedTimeline: '建议周期',
};
export const sets = {
  entries: '入驻申请',
  spaces: '空间目录',
  contracts: '合同',
  bookings: '预约记录',
  enterprises: '企业档案',
  catalog: '服务目录',
  orders: '服务订单',
  orderEvents: '订单时间线',
  orderMessages: '订单沟通',
  deliverables: '订单材料',
  reviews: '验收评价',
  policies: '政策指南',
  policyApplications: '申报进度',
  demands: '技术需求',
  achievements: '科研成果',
  cooperations: '转化项目',
  activities: '园区活动',
  registrations: '报名与签到',
  bills: '账单与发票',
  resources: '公共资源',
  configs: '系统配置',
  users: '用户与角色',
  auditLogs: '操作记录',
  aiLogs: 'AI 调用记录',
  notifications: '通知',
};
export const sections = {
  entries: ['entries'],
  space: ['spaces', 'bookings', 'contracts'],
  growth: ['enterprises'],
  services: ['catalog'],
  orders: ['orders', 'orderMessages', 'deliverables', 'reviews', 'orderEvents'],
  policies: ['policies', 'policyApplications'],
  demands: ['demands'],
  achievements: ['achievements'],
  projects: ['cooperations'],
  activities: ['activities', 'registrations'],
  bills: ['bills'],
  resources: ['resources'],
  admin: ['users', 'configs', 'auditLogs', 'aiLogs'],
};
export const relation = {
  policyId: 'policies',
  orderId: 'orders',
  activityId: 'activities',
  enterpriseId: 'enterprises',
  serviceId: 'catalog',
  spaceId: 'spaces',
  providerUserId: 'providerAccounts',
  achievementId: 'achievements',
  demandId: 'demands',
  userId: 'users',
};
export function label(key) {
  return labels[key] || sets[key] || key;
}
export function title(row, group, data = {}) {
  if (!row) return '';
  if (group === 'orders')
    return (data.catalog || []).find((s) => s.id === row.serviceId)?.name + ' · 订单 ' + row.id;
  if (group === 'policyApplications')
    return (data.policies || []).find((s) => s.id === row.policyId)?.title || '政策申报 ' + row.id;
  if (group === 'cooperations')
    return (
      (data.achievements || []).find((s) => s.id === row.achievementId)?.title || '转化项目 ' + row.id
    );
  if (group === 'registrations')
    return (data.activities || []).find((s) => s.id === row.activityId)?.title || '活动报名 ' + row.id;
  return (
    row.title ||
    row.name ||
    row.enterpriseName ||
    row.purpose ||
    row.configKey ||
    row.action ||
    row.scene ||
    (row.room && [row.building, row.floor, row.room].join(' · ')) ||
    row.content ||
    sets[group] + ' ' + row.id
  );
}
export function show(key, v, data = {}) {
  if (v == null || v === '') return '—';
  if (typeof v === 'boolean') return v ? '是' : '否';
  if (Array.isArray(v))
    return v.map((x) => (typeof x === 'object' ? (x.done ? '✓ ' : '○ ') + x.name : x)).join('　');
  if (relation[key] && Array.isArray(data[relation[key]])) {
    const r = data[relation[key]].find((x) => x.id === v);
    if (r) return title(r, relation[key], data);
  }
  if (typeof v === 'string' && /^\d{4}-\d\d-\d\dT/.test(v))
    return new Date(v).toLocaleString('zh-CN', { hour12: false });
  return v;
}
export function readFile(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(',')[1]);
    reader.onerror = () => reject(new Error('文件读取失败'));
    reader.readAsDataURL(file);
  });
}
