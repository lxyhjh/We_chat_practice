import { useEffect, useMemo, useState } from "react";
import { Text, View } from "@tarojs/components";
import Taro, { useRouter } from "@tarojs/taro";
import { getStoredSession, type AnswerRecord, type QuizData } from "../../services/api";
import "./index.scss";

export default function QuizPage() {
  const router = useRouter();
  const quizData = useMemo<QuizData | null>(() => {
    try {
      return router.params.quizData
        ? JSON.parse(decodeURIComponent(router.params.quizData))
        : null;
    } catch {
      return null;
    }
  }, [router.params.quizData]);

  const questions = quizData?.questions || [];
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedAnswers, setSelectedAnswers] = useState<string[]>([]);
  const [submitted, setSubmitted] = useState(false);
  const [records, setRecords] = useState<AnswerRecord[]>([]);
  const [startTime, setStartTime] = useState(Date.now());
  const [totalXp, setTotalXp] = useState(0);
  const current = questions[currentIndex];

  useEffect(() => {
    const storedSession = getStoredSession();
    setTotalXp(storedSession?.user.total_xp || 0);
  }, []);

  useEffect(() => {
    if (quizData?.title) {
      Taro.setNavigationBarTitle({ title: quizData.title.slice(0, 10) });
    }
  }, [quizData?.title]);

  if (!quizData || !current) {
    return (
      <View className="quiz-page empty-page">
        <Text>题目加载失败</Text>
        <View className="cta quiz-nav-primary" onClick={() => Taro.navigateBack()}>
          <Text>返回首页</Text>
        </View>
      </View>
    );
  }

  const handleOption = (key: string) => {
    if (submitted) return;
    if (current.type === "multiple") {
      setSelectedAnswers((previous) =>
        previous.includes(key)
          ? previous.filter((item) => item !== key)
          : [...previous, key],
      );
    } else {
      setSelectedAnswers([key]);
    }
  };

  const isCorrect = () =>
    current.answer.length === selectedAnswers.length &&
    current.answer.every((answer) => selectedAnswers.includes(answer));

  const handleSubmit = () => {
    if (!selectedAnswers.length) return;
    const record: AnswerRecord = {
      question_id: current.id,
      selected_answers: [...selectedAnswers],
      is_correct: isCorrect(),
      duration_ms: Date.now() - startTime,
    };
    setRecords((previous) => {
      const withoutCurrent = previous.filter((item) => item.question_id !== current.id);
      return [...withoutCurrent, record];
    });
    setSubmitted(true);
  };

  const handleNext = () => {
    if (currentIndex < questions.length - 1) {
      setCurrentIndex((index) => index + 1);
      setSelectedAnswers([]);
      setSubmitted(false);
      setStartTime(Date.now());
      return;
    }

    const currentRecord: AnswerRecord = {
      question_id: current.id,
      selected_answers: [...selectedAnswers],
      is_correct: isCorrect(),
      duration_ms: Date.now() - startTime,
    };
    const finalRecords = [...records.filter((item) => item.question_id !== current.id), currentRecord];
    Taro.navigateTo({
      url: `/pages/report/index?quizData=${encodeURIComponent(JSON.stringify(quizData))}&answerRecords=${encodeURIComponent(JSON.stringify(finalRecords))}`,
    });
  };

  const handlePrev = () => {
    if (currentIndex === 0) return;
    const previousIndex = currentIndex - 1;
    const previousRecord = records.find(
      (record) => record.question_id === questions[previousIndex].id,
    );
    setCurrentIndex(previousIndex);
    setSubmitted(Boolean(previousRecord));
    setSelectedAnswers(previousRecord?.selected_answers || []);
  };

  const progress = ((currentIndex + 1) / questions.length) * 100;
  const correctCount = records.filter((record) => record.is_correct).length;
  const submittedCorrect = submitted && isCorrect();

  const optionClass = (key: string) => {
    if (!submitted) return selectedAnswers.includes(key) ? "option selected" : "option";
    if (current.answer.includes(key)) return "option correct";
    if (selectedAnswers.includes(key)) return "option wrong";
    return "option";
  };

  return (
    <View className="quiz-page">
      <View className="status-bar quiz-status">
        <Text>09:41</Text>
        <Text>第 {currentIndex + 1} / {questions.length} 题</Text>
      </View>
      <View className="quiz-top">
        <View className="close-button" onClick={() => Taro.navigateBack()}>×</View>
        <View className="xp-badge">{totalXp} XP</View>
      </View>
      <View className="track" aria-label={`答题进度 ${Math.round(progress)}%`}>
        <View className="track-fill" style={{ width: `${progress}%` }} />
      </View>
      <View className="quiz-meta">
        <Text>第 {currentIndex + 1} 题 / 共 {questions.length} 题</Text>
        <Text>答对 {correctCount} 题</Text>
      </View>
      <Text className="quiz-title">{current.stem}</Text>
      <View className="options">
        {current.options.map((option) => (
          <View
            key={option.key}
            className={optionClass(option.key)}
            onClick={() => handleOption(option.key)}
          >
            {submitted && current.answer.includes(option.key) && (
              <View className="option-icon check">✓</View>
            )}
            {submitted && selectedAnswers.includes(option.key) && !current.answer.includes(option.key) && (
              <View className="option-icon cross">×</View>
            )}
            <Text>{option.key}. {option.text}</Text>
          </View>
        ))}
      </View>

      {!submitted && selectedAnswers.length > 0 && (
        <View className="cta confirm-button" onClick={handleSubmit}>
          <Text>确认答案</Text>
        </View>
      )}

      {submitted && (
        <>
          <View className={`feedback ${submittedCorrect ? "is-correct" : "is-wrong"}`}>
            <Text>{submittedCorrect ? "✓ 答对啦" : "× 答错了"}</Text>
            <Text>{submittedCorrect ? "+2 XP" : "+0 XP"}</Text>
          </View>
          <View className="explain-card">
            <Text className="explain-label">解析：</Text>
            <Text>{current.explanation}</Text>
          </View>
          <View className="quiz-actions">
            {currentIndex > 0 && (
              <View className="secondary-button" onClick={handlePrev}>
                <Text>上一题</Text>
              </View>
            )}
            <View className="cta quiz-nav-primary" onClick={handleNext}>
              <Text>{currentIndex < questions.length - 1 ? "继续 →" : "查看报告 →"}</Text>
            </View>
          </View>
        </>
      )}
    </View>
  );
}
