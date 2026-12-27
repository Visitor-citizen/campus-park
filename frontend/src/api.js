export async function api(path, options = {}) {
  if (import.meta.env.VITE_DEMO === '1') {
    return demoApi(path, options);
  }
  const headers = new Headers(options.headers);
  let body = options.body;
  if (
    body != null &&
    typeof body === 'object' &&
    !(body instanceof FormData) &&
    !(body instanceof Blob) &&
    !(body instanceof URLSearchParams)
  ) {
    headers.set('Content-Type', 'application/json');
    body = JSON.stringify(body);
  }
  const response = await fetch('/api' + path, { ...options, headers, body, credentials: 'same-origin' });
  const contentType = response.headers.get('content-type') || '';
  const data =
    response.status === 204
      ? null
      : contentType.includes('json')
        ? await response.json()
        : await response.text();
  if (!response.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail) ? detail.map((item) => item.msg).join('，') : detail;
    const error = new Error(message || '请求未成功，请稍后重试');
    error.status = response.status;
    throw error;
  }
  return data;
}

// 纯前端演示模式（VITE_DEMO=1 时启用）：门户数据来自静态 JSON，其余接口返回明确提示。
async function demoApi(path, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  if (path === '/portal' && method === 'GET') {
    const response = await fetch('./demo-data/portal.json');
    if (!response.ok) throw new Error('演示数据加载失败');
    return response.json();
  }
  if (path === '/auth/me' && method === 'GET') {
    const error = new Error('请先登录');
    error.status = 401;
    throw error;
  }
  const error = new Error('演示模式：后端服务未部署，当前仅门户数据可浏览');
  error.status = 503;
  throw error;
}
