import { Button, Text, Textarea, View } from '@tarojs/components'
import { useState } from 'react'
import { generateQuiz, type OptionId, type QuizQuestion } from '../../services/quiz'
import './index.css'

type Screen = 'home' | 'quiz' | 'report'

const samples = [
  {
    title: '生物知识点',
    keywords: '关键词：光能 / 叶绿体',
    content: '光合作用是绿色植物利用叶绿素，在光照下将二氧化碳和水转化为有机物并释放氧气的过程。',
  },
  {
    title: '高效记忆法',
    keywords: '关键词：主动回忆 / 复习',
    content: '主动回忆是指学习者不看资料，尝试从记忆中提取所学内容。研究表明，主动回忆和间隔复习有助于长期记忆。',
  },
]

export default function Index() {
  const [screen, setScreen] = useState<Screen>('home')
  const [content, setContent] = useState('')
  const [questions, setQuestions] = useState<QuizQuestion[]>([])
  const [answers, setAnswers] = useState<Array<OptionId | null>>([])
  const [questionIndex, setQuestionIndex] = useState(0)
  const [isGenerating, setIsGenerating] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')

  const currentQuestion = questions[questionIndex]
  const selectedOptionId = answers[questionIndex] ?? null
  const isAnswered = selectedOptionId !== null
  const correctCount = answers.reduce(
    (count, answer, index) => count + (answer === questions[index]?.correct_option_id ? 1 : 0),
    0,
  )
  const score = questions.length ? Math.round((correctCount / questions.length) * 100) : 0
  const wrongQuestions = questions
    .map((question, index) => ({ question, answer: answers[index] }))
    .filter(({ question, answer }) => answer !== question.correct_option_id)

  async function handleStartQuiz() {
    const sourceText = content.trim()
    if (isGenerating) return
    if (sourceText.length < 10) {
      setErrorMessage('请粘贴至少 10 个字的学习资料，再开始生成题目。')
      return
    }
    if (sourceText.length > 12000) {
      setErrorMessage('资料过长，请控制在 12000 字以内。')
      return
    }

    setErrorMessage('')
    setIsGenerating(true)
    try {
      const quiz = await generateQuiz(sourceText)
      setQuestions(quiz.questions)
      setAnswers(Array(quiz.questions.length).fill(null))
      setQuestionIndex(0)
      setScreen('quiz')
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : '题目生成失败，请检查网络后重试。')
    } finally {
      setIsGenerating(false)
    }
  }

  function handleAnswer(optionId: OptionId) {
    if (isAnswered) return
    setAnswers((current) => {
      const next = [...current]
      next[questionIndex] = optionId
      return next
    })
  }

  function handleNext() {
    if (!isAnswered) return
    if (questionIndex === questions.length - 1) {
      setScreen('report')
      return
    }
    setQuestionIndex((index) => index + 1)
  }

  function handleRestart() {
    setErrorMessage('')
    setScreen('home')
  }

  if (screen === 'quiz' && currentQuestion) {
    const isCorrect = selectedOptionId === currentQuestion.correct_option_id
    const progress = ((questionIndex + 1) / questions.length) * 100

    return (
      <View className='page page-quiz'>
        <View className='page-content'>
          <View className='quiz-top'>
            <Button className='exit-button' onClick={() => setScreen('home')} aria-label='返回首页'>
              ‹
            </Button>
            <Text>第 {questionIndex + 1} / {questions.length} 题</Text>
            <View className='badge'><Text>612</Text><Text>⭐</Text></View>
          </View>
          <View className='track'>
            <View className='track-progress' style={{ width: `${progress}%` }} />
          </View>
          <View className='quiz-meta'>
            <Text>第 {questionIndex + 1} 关 / 共 {questions.length} 关</Text>
            <Text>答对 {correctCount} 题</Text>
          </View>

          <Text className='question-title'>{currentQuestion.question}</Text>
          <View className='answer-list'>
            {currentQuestion.options.map((option, index) => {
              const isCorrectOption = option.id === currentQuestion.correct_option_id
              const isSelectedOption = option.id === selectedOptionId
              const answerClass = isAnswered && isCorrectOption
                ? ' correct'
                : isAnswered && isSelectedOption
                  ? ' wrong'
                  : ''

              return (
                <Button
                  key={option.id}
                  className={`answer${answerClass}`}
                  disabled={isAnswered}
                  onClick={() => handleAnswer(option.id)}
                >
                  <Text className={`answer-letter${isAnswered && isCorrectOption ? ' answer-tick' : ''}${isAnswered && isSelectedOption && !isCorrect ? ' answer-cross' : ''}`}>
                    {isAnswered && isCorrectOption ? '✓' : isAnswered && isSelectedOption && !isCorrect ? '×' : String.fromCharCode(65 + index)}
                  </Text>
                  <Text>{option.text}</Text>
                </Button>
              )
            })}
          </View>

          {isAnswered ? (
            <View className={`feedback${isCorrect ? ' feedback-correct' : ' feedback-wrong'}`}>
              <Text>{isCorrect ? '✓ 答对啦' : '✦ 再记一下'}</Text>
              <Text>
                {isCorrect
                  ? '回答正确'
                  : `正确答案：${currentQuestion.options.find((option) => option.id === currentQuestion.correct_option_id)?.text}`}
              </Text>
            </View>
          ) : null}
          {isAnswered ? (
            <View className='explanation'>
              <Text className='explanation-label'>解析：</Text>
              <Text>{currentQuestion.explanation}</Text>
            </View>
          ) : (
            <Text className='empty-note'>选择一个答案，开启本题讲解</Text>
          )}

          <View className='quiz-actions'>
            <Button
              className='secondary'
              disabled={questionIndex === 0}
              onClick={() => setQuestionIndex((index) => Math.max(0, index - 1))}
            >
              上一题
            </Button>
            <Button className='cta' disabled={!isAnswered} onClick={handleNext}>
              {questionIndex === questions.length - 1 ? '查看报告 →' : '继续 →'}
            </Button>
          </View>
        </View>
      </View>
    )
  }

  if (screen === 'report') {
    return (
      <View className='page page-report'>
        <View className='page-content'>
          <View className='top-bar'>
            <Text className='report-topic'>
              {content.trim().slice(0, 14)}{content.trim().length > 14 ? '…' : ''}
            </Text>
            <View className='badge'><Text>{correctCount} / {questions.length} 题</Text></View>
          </View>
          <Text className='report-title'>{correctCount >= 4 ? '你这局学得很稳' : '完成挑战，继续加油'}</Text>
          <Text className='report-sub'>先看结果，再看错因，下一步继续巩固。</Text>
          <View className='pills'>
            <Text className='pill'>答对 {correctCount} 题</Text>
            <Text className='pill pill-green'>错题 {wrongQuestions.length} 道</Text>
          </View>

          <View className='report-card'>
            <Text className='report-card-title'>◷ 本局表现</Text>
            <View className='mastery'>
              <View
                className='score-ring'
                style={{ background: `conic-gradient(#f28b18 ${score}%, #dfe9f2 ${score}% 100%)` }}
              >
                <Text>{score}%</Text>
              </View>
              <View className='mastery-text'>
                <Text>答对 {correctCount} / {questions.length} 题</Text>
                <View className='mini-bar'>
                  <View className='mini-bar-fill' style={{ width: `${score}%` }} />
                </View>
              </View>
            </View>
          </View>

          <View className='report-card'>
            <Text className='report-card-title'>⚠ 错题复盘</Text>
            {wrongQuestions.length ? (
              wrongQuestions.map(({ question, answer }, index) => (
                <View className='mistake-card' key={question.id}>
                  <Text className='mistake-title'>{index + 1}. {question.question}</Text>
                  <Text className='mistake-answer'>
                    你的答案：{question.options.find((option) => option.id === answer)?.text || '未作答'}
                  </Text>
                  <Text className='mistake-answer correct-text'>
                    正确答案：{question.options.find((option) => option.id === question.correct_option_id)?.text}
                  </Text>
                  <Text className='mistake-explanation'>{question.explanation}</Text>
                </View>
              ))
            ) : (
              <Text className='no-mistakes'>本轮全部答对，试着不看资料复述关键概念。</Text>
            )}
          </View>

          <View className='report-card'>
            <Text className='report-card-title'>⌯ 学习分享卡</Text>
            <View className='poster'>
              <Text>今天我完成了 {questions.length} 道学习闯关题，答对 {correctCount} 题！</Text>
              <View className='qr-placeholder' />
            </View>
          </View>

          <View className='report-actions'>
            <Button className='cta' onClick={handleRestart}>再来一组</Button>
            <Button className='secondary' disabled>海报功能暂未开放</Button>
          </View>
          <View className='tabbar'>
            <View className='tab'><Text className='glyph'>⌂</Text><Text>闯关</Text></View>
            <View className='tab'><Text className='glyph'>▣</Text><Text>题库</Text></View>
            <View className='tab active'><Text className='glyph'>♙</Text><Text>我的</Text></View>
          </View>
        </View>
      </View>
    )
  }

  return (
    <View className='page page-home'>
      <View className='page-content'>
        <View className='top-bar'>
          <View className='hello'>
            <Text className='tiny-icon'>✦</Text>
            <Text>你好，学习者</Text>
          </View>
          <View className='badge'><Text>612</Text><Text>⭐</Text></View>
        </View>
        <Text className='home-title'>今天想闯哪一关？</Text>
        <View className='input-heading'>
          <Text className='tag'>输入你想学的内容</Text>
          <View className='mascot'><Text className='mascot-face'>•ᴗ•</Text></View>
        </View>
        <Textarea
          className='input-box'
          value={content}
          maxlength={12000}
          disabled={isGenerating}
          placeholder={'粘贴一段课堂笔记或复习资料…\n例如：光合作用是怎样进行的？'}
          onInput={(event) => {
            setContent(event.detail.value)
            if (errorMessage) setErrorMessage('')
          }}
        />
        {errorMessage ? <Text className='error-message'>{errorMessage}</Text> : null}
        <Button className='cta start-button' loading={isGenerating} disabled={isGenerating} onClick={handleStartQuiz}>
          {isGenerating ? '正在生成 5 道题…' : '→ 开始生成 5 道题'}
        </Button>
        <View className='hint-grid'>
          {samples.map((sample) => (
            <Button
              className='hint'
              key={sample.title}
              disabled={isGenerating}
              onClick={() => {
                setContent(sample.content)
                setErrorMessage('')
              }}
            >
              <Text className='check-small'>✓</Text>
              <View className='hint-copy'>
                <Text className='hint-title'>{sample.title}</Text>
                <Text className='hint-description'>{sample.keywords}</Text>
              </View>
            </Button>
          ))}
        </View>
        <Text className='section-title'>未完成关卡</Text>
        <View className='level'>
          <View className='level-icon level-math'><Text>✦</Text></View>
          <View className='level-name'><Text>本周学习计划</Text><Text className='level-subtitle'>已完成 3 / 5 关</Text></View>
          <View className='ring'><Text>60%</Text></View>
        </View>
        <View className='level'>
          <View className='level-icon level-science'><Text>✦</Text></View>
          <View className='level-name'><Text>错题再复习</Text><Text className='level-subtitle'>还有 4 道待巩固</Text></View>
          <View className='ring ring-blue'><Text>40%</Text></View>
        </View>
        <View className='tabbar'>
          <View className='tab active'><Text className='glyph'>⌂</Text><Text>闯关</Text></View>
          <View className='tab'><Text className='glyph'>▣</Text><Text>题库</Text></View>
          <View className='tab'><Text className='glyph'>♙</Text><Text>我的</Text></View>
        </View>
      </View>
    </View>
  )
}
