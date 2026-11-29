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

async function request<T>(path: string, options: Taro.request.Option = {}): Promise<T> {
  const response = await Taro.request({
    url: `${BASE_URL}${path}`,
    method: options.method || "GET",
    data: options.data,
    header: {
      "Content-Type": "application/json",
      ...(options.header || {}),
    },
    timeout: options.timeout || 60000,
  });
  const body = response.data as ApiResponse<T>;
  if (body.code !== 0) {
    throw new Error(body.message || "请求失败");
  }
  return body.data;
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
  questions: Question[];
  answer_records: AnswerRecord[];
}): Promise<ReportData> {
  return request<ReportData>("/report/generate", {
    method: "POST",
    data: params,
    timeout: 60000,
  });
}
