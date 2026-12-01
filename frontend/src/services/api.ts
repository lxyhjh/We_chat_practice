import Taro from "@tarojs/taro";

declare const API_BASE_URL: string;

const BASE_URL = API_BASE_URL;

export interface ApiResponse<T> {
  code: number;
  message: string;
  data: T;
}

export interface QuestionOption {
  key: string;
  text: string;
}

export interface Question {
  id: string;
  type: "single" | "multiple" | "judge";
  stem: string;
  options: QuestionOption[];
  answer: string[];
  explanation: string;
  knowledge_point: string;
  difficulty: "easy" | "medium" | "hard";
}

export interface QuizData {
  quiz_id: string;
  title: string;
  summary: string;
  questions: Question[];
  image_notice?: string | null;
  completion_ticket?: string | null;
}

export interface AnswerRecord {
  question_id: string;
  selected_answers: string[];
  is_correct: boolean;
  duration_ms: number;
}

export interface ReportData {
  accuracy: number;
  mastered_points: string[];
  weak_points: string[];
  three_line_summary: string[];
  advice: string[];
  share_quote: string;
}

export interface QuizTaskStatus {
  task_id: string;
  status: "pending" | "running" | "completed" | "failed";
  result: QuizData | null;
  error_message: string | null;
}

export interface UserProfile {
  id: string;
  created_at: string;
  total_xp: number;
  completed_quiz_count: number;
}

export interface AuthSession {
  access_token: string;
  refresh_token: string;
  token_type: "Bearer";
  expires_in: number;
  user: UserProfile;
}

export interface HistorySummary {
  id: string;
  quiz_id: string;
  title: string;
  completed_at: string;
  question_count: number;
  correct_count: number;
  accuracy: number;
  xp_awarded: number;
}

export interface HistoryPage {
  items: HistorySummary[];
  next_cursor: string | null;
}

export interface HistoryDetail extends HistorySummary {
  questions: Question[];
  answer_records: AnswerRecord[];
  report: ReportData;
}

interface ApiResult<T> {
  body: ApiResponse<T>;
  statusCode: number;
}

const SESSION_STORAGE_KEY = "chuangguan-user-session";
let refreshInFlight: Promise<AuthSession> | null = null;

class ApiRequestError extends Error {
  constructor(message: string, readonly statusCode: number) {
    super(message);
    this.name = "ApiRequestError";
  }
}

export function getStoredSession(): AuthSession | null {
  const session = Taro.getStorageSync(SESSION_STORAGE_KEY) as AuthSession | undefined;
  if (
    !session ||
    typeof session.access_token !== "string" ||
    typeof session.refresh_token !== "string" ||
    !session.user
  ) {
    return null;
  }
  return session;
}

function storeSession(session: AuthSession) {
  Taro.setStorageSync(SESSION_STORAGE_KEY, session);
}

export function updateStoredProfile(profile: UserProfile) {
  const session = getStoredSession();
  if (session) storeSession({ ...session, user: profile });
}

function clearStoredSession() {
  Taro.removeStorageSync(SESSION_STORAGE_KEY);
}

async function sendRequest<T>(
  path: string,
  options: Taro.request.Option,
  accessToken?: string,
): Promise<ApiResult<T>> {
  const response = await Taro.request({
    url: `${BASE_URL}${path}`,
    method: options.method || "GET",
    data: options.data,
    header: {
      "Content-Type": "application/json",
      ...(options.header || {}),
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
    },
    timeout: options.timeout || 60000,
  });
  return {
    body: response.data as ApiResponse<T>,
    statusCode: response.statusCode,
  };
}

async function refreshSession(): Promise<AuthSession> {
  if (refreshInFlight) return refreshInFlight;
  const current = getStoredSession();
  if (!current?.refresh_token) {
    throw new ApiRequestError("登录状态已失效，请重新登录", 401);
  }

  refreshInFlight = (async () => {
    const result = await sendRequest<AuthSession>(
      "/auth/refresh",
      {
        method: "POST",
        data: { refresh_token: current.refresh_token },
      },
    );
    if (result.statusCode < 200 || result.statusCode >= 300 || result.body.code !== 0) {
      throw new ApiRequestError(
        result.body.message || "登录状态已失效，请重新登录",
        result.statusCode,
      );
    }
    storeSession(result.body.data);
    return result.body.data;
  })();

  try {
    return await refreshInFlight;
  } finally {
    refreshInFlight = null;
  }
}

async function request<T>(
  path: string,
  options: Taro.request.Option = {},
  retryAuthentication = true,
): Promise<T> {
  let session = getStoredSession();
  let result = await sendRequest<T>(path, options, session?.access_token);
  if (result.statusCode === 401 && retryAuthentication && session?.refresh_token) {
    try {
      session = await refreshSession();
    } catch (error) {
      if (error instanceof ApiRequestError && error.statusCode === 401) {
        clearStoredSession();
      }
      throw error;
    }
    result = await sendRequest<T>(path, options, session.access_token);
    if (result.statusCode === 401) clearStoredSession();
  }
  if (result.statusCode < 200 || result.statusCode >= 300 || result.body.code !== 0) {
    throw new ApiRequestError(
      result.body.message || "请求失败，请稍后重试",
      result.statusCode,
    );
  }
  return result.body.data;
}

export async function loginWithWechat(): Promise<AuthSession> {
  const loginResult = await Taro.login();
  if (!loginResult.code) {
    throw new Error(loginResult.errMsg || "微信登录失败，请重试");
  }
  const session = await request<AuthSession>(
    "/auth/wechat/login",
    {
      method: "POST",
      data: { code: loginResult.code },
    },
    false,
  );
  storeSession(session);
  return session;
}

export async function loginAsTestGuest(): Promise<AuthSession> {
  const session = await request<AuthSession>(
    "/auth/test/login",
    { method: "POST" },
    false,
  );
  storeSession(session);
  return session;
}

export async function logout(): Promise<void> {
  if (!getStoredSession()) return;
  await request<{ logged_out: boolean }>("/auth/logout", { method: "POST" });
  clearStoredSession();
}

export async function deleteAccount(): Promise<void> {
  await request<{ deleted: boolean }>("/users/me", { method: "DELETE" });
  clearStoredSession();
}

export async function getMyProfile(): Promise<UserProfile> {
  const profile = await request<UserProfile>("/users/me");
  updateStoredProfile(profile);
  return profile;
}

export async function getMyHistory(
  limit = 20,
  cursor?: string,
): Promise<HistoryPage> {
  const query = [`limit=${limit}`];
  if (cursor) query.push(`cursor=${encodeURIComponent(cursor)}`);
  return request<HistoryPage>(`/users/me/history?${query.join("&")}`);
}

export async function getHistoryDetail(historyId: string): Promise<HistoryDetail> {
  return request<HistoryDetail>(`/users/me/history/${encodeURIComponent(historyId)}`);
}

export async function saveCompletedHistory(params: {
  completion_ticket: string;
  quiz: Pick<QuizData, "quiz_id" | "title" | "summary" | "questions">;
  answer_records: AnswerRecord[];
  report: ReportData;
}): Promise<HistorySummary> {
  return request<HistorySummary>("/users/me/history", {
    method: "POST",
    data: params,
  });
}

export async function generateQuizAsync(
  userInput: string,
  questionCount = 5,
): Promise<{ task_id: string }> {
  return request<{ task_id: string }>("/quiz/generate/async", {
    method: "POST",
    data: {
      user_input: userInput,
      question_count: questionCount,
      difficulty: "mixed",
      generate_images: false,
    },
    timeout: 30000,
  });
}

export async function getQuizTaskStatus(taskId: string): Promise<QuizTaskStatus> {
  return request<QuizTaskStatus>(`/quiz/task/${taskId}`, { timeout: 30000 });
}

export async function pollQuizTask(
  taskId: string,
  onStatus?: (status: QuizTaskStatus["status"]) => void,
): Promise<QuizData> {
  for (let attempt = 0; attempt < 60; attempt += 1) {
    const task = await getQuizTaskStatus(taskId);
    onStatus?.(task.status);
    if (task.status === "completed" && task.result) {
      return task.result;
    }
    if (task.status === "failed") {
      throw new Error(task.error_message || "题目生成失败，请重试");
    }
    await new Promise<void>((resolve) => setTimeout(resolve, attempt < 10 ? 1000 : 2000));
  }
  throw new Error("题目生成超时，请重试");
}

export async function generateReport(params: {
  quiz_id: string;
  topic: string;
  summary?: string;
  completion_ticket?: string | null;
  questions: Question[];
  answer_records: AnswerRecord[];
}): Promise<ReportData> {
  return request<ReportData>("/report/generate", {
    method: "POST",
    data: params,
    timeout: 60000,
  });
}
