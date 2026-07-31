import axios from 'axios';

const client = axios.create({
  baseURL: '/api/v1',
});

// ─── Auto-auth: get service-account token at module init ─────────────────────
// The backend requires Bearer tokens on its endpoints. Since this is an
// internal tool with no login screen, we auto-authenticate with the QA
// service account credentials on startup.
let _cachedToken: string | null = null;

async function getServiceToken(): Promise<string> {
  if (_cachedToken) return _cachedToken;
  const res = await axios.post('/api/v1/auth/login', {
    email: 'qa@pharma.com',
    password: 'password',
  });
  _cachedToken = res.data.access_token;
  return _cachedToken!;
}

// Request interceptor — transparently attaches the service token
client.interceptors.request.use(async (config) => {
  try {
    const token = await getServiceToken();
    config.headers.Authorization = `Bearer ${token}`;
  } catch {
    // If auto-auth fails, proceed without a token (backend will return 401)
  }
  return config;
});

// Response interceptor — retry once on 401 with fresh token
client.interceptors.response.use(
  (res) => res,
  async (error) => {
    if (error.response?.status === 401 && !error.config?._retry) {
      _cachedToken = null; // invalidate cache
      error.config._retry = true;
      try {
        const token = await getServiceToken();
        error.config.headers.Authorization = `Bearer ${token}`;
        return client(error.config);
      } catch {
        return Promise.reject(error);
      }
    }
    return Promise.reject(error);
  }
);

export default client;
