import axios from 'axios'
import { ElMessage } from 'element-plus'

const request = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '',
  timeout: 30000,
  withCredentials: true,
})

request.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status
    const detail = error?.response?.data?.detail

    switch (status) {
      case 401:
        ElMessage.error('登录已过期，请重新登录')
        window.location.href = '/login'
        break
      case 403:
        ElMessage.error('没有权限执行此操作')
        break
      case 404:
        ElMessage.error('请求的资源不存在')
        break
      case 422:
      case 400:
        ElMessage.error(detail || '请求参数错误')
        break
      case 500:
      case 503:
        ElMessage.error('服务器繁忙，请稍后重试')
        break
      default:
        ElMessage.error('网络连接失败，请检查网络')
    }
    return Promise.reject(error)
  },
)

export default request
