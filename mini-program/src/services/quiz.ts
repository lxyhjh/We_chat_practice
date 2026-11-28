import Taro from '@tarojs/taro'

export type OptionId = 'A' | 'B' | 'C' | 'D'

export interface QuizOption {
  id: OptionId
  text: string
}

export interface QuizQuestion {
  id: string
  question: string
  options: QuizOption[]
  correct_option_id: OptionId
  explanation: string
}

export interface QuizResponse {
  questions: QuizQuestion[]
}

const optionIds: OptionId[] = ['A', 'B', 'C', 'D']
const configuredApiBaseUrl = (process.env.TARO_APP_API_BASE_URL || '').trim().replace(/\/+$/, '')
const apiBaseUrl = configuredApiBaseUrl || (
  process.env.NODE_ENV === 'development' ? 'http://127.0.0.1:8000' : ''
)

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function isOptionId(value: unknown): value is OptionId {
  return value === 'A' || value === 'B' || value === 'C' || value === 'D'
}

function isQuizResponse(value: unknown): value is QuizResponse {
  if (!isRecord(value) || !Array.isArray(value.questions) || value.questions.length !== 5) {
    return false
  }

  return value.questions.every((item) => {
    if (
      !isRecord(item) ||
      typeof item.id !== 'string' ||
      typeof item.question !== 'string' ||
      !item.question.trim() ||
      typeof item.explanation !== 'string' ||
      !item.explanation.trim() ||
      !isOptionId(item.correct_option_id) ||
      !Array.isArray(item.options) ||
      item.options.length !== 4
    ) {
      return false
    }

    return item.options.every(
      (option, index) =>
        isRecord(option) &&
        option.id === optionIds[index] &&
        typeof option.text === 'string' &&
        Boolean(option.text.trim())
    )
  })
}

function errorDetail(data: unknown): string | undefined {
  if (isRecord(data) && typeof data.detail === 'string') {
    return data.detail
  }
  return undefined
}

export async function generateQuiz(content: string): Promise<QuizResponse> {
  if (!apiBaseUrl) {
    throw new Error('请先在 mini-program/.env.development 配置 TARO_APP_API_BASE_URL。')
  }

  let response: Taro.request.SuccessCallbackResult<unknown>
  try {
    response = await Taro.request<unknown, { content: string }>({
      url: `${apiBaseUrl}/api/quiz/generate`,
      method: 'POST',
      data: { content },
      timeout: 60000,
      header: { 'content-type': 'application/json' },
    })
  } catch (error) {
    const message = isRecord(error) && typeof error.errMsg === 'string'
      ? error.errMsg
      : error instanceof Error
        ? error.message
        : '未知网络错误'
    throw new Error(`连接后端失败：${message}`)
  }

  if (response.statusCode < 200 || response.statusCode >= 300) {
    throw new Error(errorDetail(response.data) || `题目生成失败（HTTP ${response.statusCode}）。`)
  }

  if (!isQuizResponse(response.data)) {
    throw new Error('后端返回的题目格式不正确，请稍后重试。')
  }

  return response.data
}
