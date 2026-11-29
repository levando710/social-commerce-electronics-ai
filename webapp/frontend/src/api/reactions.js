// Heart reactions on posts. Both calls are idempotent and return { postId, isReacted, reactionCount }.
import { api } from './client.js';

export const react = (postId) => api.put(`/posts/${postId}/reactions`);
export const unreact = (postId) => api.del(`/posts/${postId}/reactions`);
