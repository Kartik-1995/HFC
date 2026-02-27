export interface ScoresDto {
  rigor: number;
  cross_domain: number;
  discussion_trigger: number;
  novelty: number;
  weighted_total: number;
}

export interface CandidateDto {
  content_id: string;
  title: string;
  summary: string;
  url: string;
  domain: string;
  source_id: string;
  source_name?: string;
  publication_type: string;
  published_at?: string | null;
  image_url?: string | null;
  scores: ScoresDto;
  why_interesting: string;
  user_why_interesting?: string;
  status: 'pending' | 'approved' | 'rejected';
  rejection_reason?: string;
  above_threshold?: boolean;
}

export type PublishedFilter = 'today' | 'yesterday' | 'this_week' | 'custom';

/** Base URL for API requests. In dev with Vite proxy use ''; on Vercel set VITE_API_URL to your backend. */
function apiBase(): string {
  const base = import.meta.env?.VITE_API_URL;
  return typeof base === 'string' && base.length > 0 ? base.replace(/\/$/, '') : '';
}

function apiUrl(path: string): string {
  return `${apiBase()}${path.startsWith('/') ? path : '/' + path}`;
}

export interface FetchCandidatesResponse {
  candidates: CandidateDto[];
  fallback_used?: boolean;
  fallback_message?: string | null;
}

export async function fetchCandidates(params?: {
  published_filter?: PublishedFilter;
  start_date?: string;
  end_date?: string;
}): Promise<FetchCandidatesResponse> {
  const search = new URLSearchParams();
  search.set('published_filter', params?.published_filter ?? 'this_week');
  if (params?.start_date) search.set('start_date', params.start_date);
  if (params?.end_date) search.set('end_date', params.end_date);
  const qs = search.toString();
  const url = apiUrl(`/api/candidates?${qs}`);
  const res = await fetch(url);
  if (res.status === 404) return { candidates: [], fallback_used: false, fallback_message: null };
  if (!res.ok) throw new Error('Failed to fetch articles');
  const data = await res.json();
  if (Array.isArray(data)) return { candidates: data, fallback_used: false, fallback_message: null };
  return {
    candidates: data.candidates ?? [],
    fallback_used: data.fallback_used ?? false,
    fallback_message: data.fallback_message ?? null,
  };
}

export async function runPipeline(): Promise<{
  ingested_count: number;
  scored_count: number;
  candidates: CandidateDto[];
}> {
  const res = await fetch(apiUrl('/api/pipeline/run'), { method: 'POST' });
  if (!res.ok) throw new Error('Pipeline run failed');
  return res.json();
}

export async function approveCandidate(contentId: string): Promise<{ status: string }> {
  const res = await fetch(apiUrl(`/api/candidates/approve/${encodeURIComponent(contentId)}`), { method: 'POST' });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error((err as { detail?: string }).detail || 'Approve failed');
  }
  return res.json();
}

export async function rejectCandidate(contentId: string, reason: string): Promise<{ status: string }> {
  const res = await fetch(apiUrl(`/api/candidates/reject/${encodeURIComponent(contentId)}`), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reason }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error((err as { detail?: string }).detail || 'Reject failed');
  }
  return res.json();
}

export async function generateSlackPost(contentId: string): Promise<{
  content_id: string;
  draft: { header: string; core_summary: string; tension_framing: string; sharp_prompt: string; category_tag: string };
  full_text: string;
}> {
  const res = await fetch(apiUrl('/api/generate-slack-post'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content_id: contentId }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error((err as { detail?: string }).detail || 'Generate failed');
  }
  return res.json();
}

export async function postToSlack(contentId: string): Promise<{ status: string; posted_to_slack: boolean }> {
  const res = await fetch(apiUrl('/api/post-to-slack'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content_id: contentId }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error((err as { detail?: string }).detail || 'Post failed');
  }
  return res.json();
}

// --- Review queue (for pending drafts from old flow; keep for rejection log)
export interface ReviewItemDto {
  content_id: string;
  domain: string;
  url: string;
  draft_header: string;
  draft_summary: string;
  draft_tension: string;
  draft_prompt: string;
  category_tag: string;
  status: string;
  created_at: string | null;
  reviewed_at: string | null;
  rejection_reason: string | null;
  edited_text: string | null;
}

export async function fetchPending(): Promise<ReviewItemDto[]> {
  const res = await fetch(apiUrl('/api/review/pending'));
  if (!res.ok) throw new Error('Failed to fetch pending');
  return res.json();
}

export async function approve(contentId: string): Promise<{ status: string; posted_to_slack: boolean }> {
  const res = await fetch(apiUrl(`/api/review/approve/${encodeURIComponent(contentId)}`), { method: 'POST' });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error((err as { detail?: string }).detail || 'Approve failed');
  }
  return res.json();
}

export async function reject(contentId: string, reason: string): Promise<{ status: string }> {
  const res = await fetch(apiUrl(`/api/review/reject/${encodeURIComponent(contentId)}`), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reason }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error((err as { detail?: string }).detail || 'Reject failed');
  }
  return res.json();
}

export async function edit(contentId: string, editedText: string): Promise<{ status: string }> {
  const res = await fetch(apiUrl(`/api/review/edit/${encodeURIComponent(contentId)}`), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ edited_text: editedText }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error((err as { detail?: string }).detail || 'Edit failed');
  }
  return res.json();
}

export interface RejectionLogEntry {
  content_id: string;
  reason: string;
  at: string;
}

export async function fetchRejectionLog(): Promise<RejectionLogEntry[]> {
  const res = await fetch(apiUrl('/api/review/rejection-log'));
  if (!res.ok) throw new Error('Failed to fetch rejection log');
  return res.json();
}

// --- User-submitted articles (feedback loop)
export interface SubmissionDto {
  id: string;
  url: string;
  why_interesting: string;
  submitted_at: string;
  title: string | null;
  summary: string | null;
  domain: string | null;
  status: string;
}

export async function submitArticle(url: string, whyInteresting: string): Promise<{ status: string; submission: SubmissionDto }> {
  const res = await fetch(apiUrl('/api/submit-article'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url, why_interesting: whyInteresting }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error((err as { detail?: string }).detail || 'Submit failed');
  }
  return res.json();
}

export async function fetchSubmissions(limit = 50): Promise<SubmissionDto[]> {
  const res = await fetch(apiUrl(`/api/submissions?limit=${limit}`));
  if (!res.ok) throw new Error('Failed to fetch submissions');
  const data = await res.json();
  return Array.isArray(data) ? data : [];
}
