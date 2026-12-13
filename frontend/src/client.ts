// The one configured instance of the generated client (src/api/api.ts is generated, don't edit it).
import { Api } from './api/api'

const API_URL: string = import.meta.env.VITE_API_URL ?? ''

export const api = new Api({ baseUrl: API_URL })

// image paths from the API ("/cliparts/...") are relative to the backend, not to the frontend
export const asset = (path: string) => API_URL + path
