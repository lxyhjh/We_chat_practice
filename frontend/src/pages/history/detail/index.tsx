import { useEffect, useState } from "react";
import { Text, View } from "@tarojs/components";
import Taro, { useRouter } from "@tarojs/taro";
import { getHistoryDetail, type HistoryDetail } from "../../../services/api";
import "./index.scss";

export default function HistoryDetailPage() {
  const router = useRouter();
  const historyId = router.params.historyId || "";
  const [detail, setDetail] = useState<HistoryDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState("");

  const loadDetail = async () => {
    if (!historyId) {
      setLoading(false);
      setErrorMessage("历史记录编号无效");
      return;
    }
    setLoading(true);
    setErrorMessage("");
    try {
      setDetail(await getHistoryDetail(historyId));
    } catch (error) {
      const message = error instanceof Error ? error.message : "历史报告加载失败";
      setErrorMessage(message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadDetail();
  }, [historyId]);

  if (loading) {
    return (
      <View className="history-detail-page">
        <View className="history-detail-status"><Text>10:24</Text><Text>◖ Wi-Fi ▰</Text></View>
        <View className="history-detail-loading">正在加载历史报告...</View>
      </View>
    );
  }

  if (errorMessage || !detail) {
    return (
      <View className="history-detail-page">
        <View className="history-detail-status"><Text>10:24</Text><Text>◖ Wi-Fi ▰</Text></View>
        <View className="history-detail-nav">
          <Text className="history-detail-back" onClick={() => Taro.navigateBack()}>‹</Text>
          <Text className="history-detail-nav-title">本局学习报告</Text>
          <Text>⋯</Text>
        </View>
        <View className="history-detail-empty">
          <Text>{errorMessage || "历史报告不存在"}</Text>
          <View className="history-detail-button secondary" onClick={() => void loadDetail()}>
            重试
          </View>
        </View>
      </View>
    );
  }

  const answerById = new Map(
    detail.answer_records.map((record) => [record.question_id, record]),
  );

  return (
    <View className="history-detail-page">
      <View className="history-detail-status">
        <Text>10:24</Text>
        <Text>◖ Wi-Fi ▰</Text>
      </View>
      <View className="history-detail-nav">
        <Text className="history-detail-back" onClick={() => Taro.navigateBack()}>‹</Text>
        <Text className="history-detail-nav-title">本局学习报告</Text>
        <Text>⋯</Text>
      </View>

      <View className="history-detail-card">
        <Text className="history-detail-topic">{detail.title}</Text>
        <View className="history-detail-chips">
          <Text className="history-detail-chip">
            答对 {detail.correct_count} / {detail.question_count} 题
          </Text>
          <Text className="history-detail-chip xp">+{detail.xp_awarded} XP</Text>
        </View>
      </View>

      <View className="history-detail-card">
        <View className="history-detail-result">
          <View
            className="history-detail-ring"
            style={{
              background: `conic-gradient(#0877e8 0 ${detail.accuracy}%, #dcebf7 ${detail.accuracy}% 100%)`,
            }}
          >
            <View className="history-detail-ring-inner">{detail.accuracy}%</View>
          </View>
          <View className="history-detail-result-copy">
            <Text className="history-detail-result-title">这局学得很稳！</Text>
            <Text>{detail.question_count} 道题已完成</Text>
            <Text>正确率以实际答题记录计算</Text>
          </View>
        </View>
      </View>

      {detail.report.weak_points.length > 0 && (
        <View className="history-detail-card">
          <Text className="history-detail-section">最该补的知识点</Text>
          {detail.report.weak_points.map((point, index) => (
            <Text className="history-detail-line" key={`${index}-${point}`}>
              <Text className="history-detail-accent">{String(index + 1).padStart(2, "0")}</Text>
              {"　"}{point}
            </Text>
          ))}
        </View>
      )}

      <View className="history-detail-card">
        <Text className="history-detail-section">本局学习总结</Text>
        {detail.report.three_line_summary.map((line, index) => (
          <Text className="history-detail-line" key={`${index}-${line}`}>{line}</Text>
        ))}
        {detail.report.advice.map((line, index) => (
          <Text className="history-detail-line" key={`advice-${index}`}>建议：{line}</Text>
        ))}
        <Text className="history-detail-quote">{detail.report.share_quote}</Text>
      </View>

      <View className="history-detail-card">
        <Text className="history-detail-section">本局答题</Text>
        {detail.questions.map((question, index) => {
          const answer = answerById.get(question.id);
          const selected = answer?.selected_answers || [];
          const correct = answer?.is_correct === true;
          return (
            <View className="history-detail-question" key={question.id}>
              <Text className="history-detail-question-title">
                {index + 1}. {question.stem}
              </Text>
              <Text className={correct ? "history-answer correct" : "history-answer wrong"}>
                {correct ? "答对" : "答错"} · 你的答案：{selected.join("、") || "未作答"}
              </Text>
              <Text className="history-answer">正确答案：{question.answer.join("、")}</Text>
              <Text className="history-answer-explanation">{question.explanation}</Text>
            </View>
          );
        })}
      </View>

      <View
        className="history-detail-button primary"
        onClick={() => Taro.reLaunch({ url: "/pages/index/index" })}
      >
        再来一组　▶
      </View>
      <Text className="history-detail-footnote">个人历史仅本人可见 · 删除账号后永久清除</Text>
    </View>
  );
}
