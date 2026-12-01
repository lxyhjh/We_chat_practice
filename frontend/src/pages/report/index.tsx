import { useEffect, useMemo, useState } from "react";
import { Text, View } from "@tarojs/components";
import Taro, { useRouter } from "@tarojs/taro";
import {
  generateReport,
  getMyProfile,
  getStoredSession,
  loginWithWechat,
  saveCompletedHistory,
  type AnswerRecord,
  type QuizData,
  type ReportData,
} from "../../services/api";
import "./index.scss";

async function saveRound(
  quizData: QuizData,
  answerRecords: AnswerRecord[],
  report: ReportData,
) {
  if (!quizData.completion_ticket) {
    throw new Error("本局保存凭证不可用，请完成新闯关后再保存");
  }
  await saveCompletedHistory({
    completion_ticket: quizData.completion_ticket,
    quiz: {
      quiz_id: quizData.quiz_id,
      title: quizData.title,
      summary: quizData.summary,
      questions: quizData.questions,
    },
    answer_records: answerRecords,
    report,
  });
  await getMyProfile();
}

function headingForAccuracy(accuracy: number) {
  if (accuracy >= 100) return "满分通关，太厉害了!";
  if (accuracy >= 80) return "表现优秀，继续保持!";
  if (accuracy >= 60) return "你这局学得很稳";
  if (accuracy >= 40) return "有进步空间，加油!";
  return "别灰心，下次会更好!";
}

export default function ReportPage() {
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
  const answerRecords = useMemo<AnswerRecord[]>(() => {
    try {
      return router.params.answerRecords
        ? JSON.parse(decodeURIComponent(router.params.answerRecords))
        : [];
    } catch {
      return [];
    }
  }, [router.params.answerRecords]);

  const correctCount = answerRecords.filter((record) => record.is_correct).length;
  const localAccuracy = answerRecords.length
    ? Math.round((correctCount / answerRecords.length) * 100)
    : 0;
  const [report, setReport] = useState<ReportData | null>(null);
  const [loading, setLoading] = useState(true);
  const [loggedIn, setLoggedIn] = useState(Boolean(getStoredSession()));
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [saveError, setSaveError] = useState("");

  useEffect(() => {
    let cancelled = false;
    if (!quizData) {
      setLoading(false);
      return;
    }
    const loadReport = async () => {
      let nextReport: ReportData;
      try {
        nextReport = await generateReport({
          quiz_id: quizData.quiz_id,
          topic: quizData.title,
          summary: quizData.summary,
          completion_ticket: quizData.completion_ticket,
          questions: quizData.questions,
          answer_records: answerRecords,
        });
      } catch {
        nextReport = {
          accuracy: localAccuracy,
          mastered_points: [],
          weak_points: [],
          three_line_summary: [
            `本次答对 ${correctCount} 题。`,
            `本次答错 ${answerRecords.length - correctCount} 题。`,
            "复习错题解析可以提升掌握度。",
          ],
          advice: ["先复习答错题目的解析，再用相同主题重做一次。"],
          share_quote: "今天又完成了一次知识闯关。",
        };
      }
      if (cancelled) return;
      setReport(nextReport);
      setLoading(false);

      const currentSession = getStoredSession();
      setLoggedIn(Boolean(currentSession));
      if (!currentSession || !quizData.completion_ticket) return;

      setSaving(true);
      try {
        await saveRound(quizData, answerRecords, nextReport);
        if (!cancelled) setSaved(true);
      } catch (error) {
        if (!cancelled) {
          setSaveError(error instanceof Error ? error.message : "本局保存失败，请重试");
        }
      } finally {
        if (!cancelled) setSaving(false);
      }
    };
    void loadReport();
    return () => {
      cancelled = true;
    };
  }, [answerRecords, quizData, correctCount, localAccuracy]);

  const accuracy = report?.accuracy ?? localAccuracy;
  const wrongCount = answerRecords.length - correctCount;

  const handleAgain = () => {
    Taro.reLaunch({ url: "/pages/index/index" });
  };

  const handlePoster = () => {
    Taro.showToast({ title: "海报功能后续开放", icon: "none" });
  };

  const handleSaveRound = async () => {
    if (!quizData || !report || loading || saving) return;
    setSaving(true);
    setSaveError("");
    try {
      if (!getStoredSession()) {
        await loginWithWechat();
        setLoggedIn(true);
      }
      await saveRound(quizData, answerRecords, report);
      setSaved(true);
      Taro.showToast({ title: "已保存到闯关历史", icon: "success" });
    } catch (error) {
      const message = error instanceof Error ? error.message : "本局保存失败，请重试";
      setSaveError(message);
      Taro.showToast({ title: message, icon: "none" });
    } finally {
      setSaving(false);
    }
  };

  return (
    <View className="report-page">
      <View className="status-bar report-status">
        <Text>09:49</Text>
        <Text>通关报告</Text>
      </View>
      <View className="report-topbar">
        <Text>{quizData?.title || "闯关报告"}</Text>
        <View className="xp-badge">+{10 + correctCount * 2} XP</View>
      </View>
      <Text className="report-heading">{headingForAccuracy(accuracy)}</Text>
      <Text className="report-subtitle">先看结果，再看错因，最后给你下一步建议。</Text>
      <View className="report-pills">
        <View className="report-pill green">答对 {correctCount} 题</View>
        <View className="report-pill red">答错 {wrongCount} 题</View>
      </View>

      {loading ? (
        <View className="report-loading">AI 正在生成报告...</View>
      ) : (
        <>
          <View className="report-card">
            <Text className="card-title">掌握度</Text>
            <View className="mastery">
              <View
                className="mastery-ring"
                style={{ background: `conic-gradient(#086bdd 0 ${accuracy}%, #dfe9f2 ${accuracy}% 100%)` }}
              >
                <View className="mastery-ring-inner">{accuracy}%</View>
              </View>
              <View className="mastery-detail">
                <Text>
                  {report?.three_line_summary?.[0] ||
                    `本次答对 ${correctCount} 题，正确率 ${accuracy}%`}
                </Text>
                <View className="mastery-bar">
                  <View className="mastery-fill" style={{ width: `${accuracy}%` }} />
                </View>
              </View>
            </View>
          </View>

          {report?.weak_points && report.weak_points.length > 0 && (
            <View className="report-card">
              <Text className="card-title">最该补的 {report.weak_points.length} 点</Text>
              <View className="weak-list">
                {report.weak_points.map((point, index) => (
                  <Text key={index}>{index + 1}. {point}</Text>
                ))}
              </View>
            </View>
          )}

          {report?.three_line_summary && (
            <View className="report-card">
              <Text className="card-title">知识总结</Text>
              <View className="summary-list">
                {report.three_line_summary.map((line, index) => (
                  <Text key={index}>{index + 1}. {line}</Text>
                ))}
              </View>
            </View>
          )}

          {report?.advice && report.advice.length > 0 && (
            <View className="report-card">
              <Text className="card-title">下一步建议</Text>
              {report.advice.map((item, index) => (
                <Text key={index} className="advice-item">• {item}</Text>
              ))}
            </View>
          )}

          <View className="report-card">
            <Text className="card-title">分享海报</Text>
            <View className="poster-preview">
              <Text className="poster-text">
                {report?.share_quote || "今天又完成了一次知识闯关！"}
              </Text>
              <View className="qr-placeholder" />
            </View>
          </View>
        </>
      )}

      {saved && <View className="report-save-status">✓ 本局已保存到我的闯关历史</View>}
      {!saved && !loading && quizData?.completion_ticket && (
        <View className="report-save-area">
          {saveError && <Text className="report-save-error">{saveError}</Text>}
          <View
            className={`report-save-button ${saving ? "is-loading" : ""}`}
            onClick={!saving ? handleSaveRound : undefined}
          >
            <Text>
              {saving
                ? "正在保存本局..."
                : loggedIn
                  ? "重试保存本局"
                  : "微信登录并保存本局"}
            </Text>
          </View>
        </View>
      )}
      {!saved && !loading && loggedIn && !quizData?.completion_ticket && (
        <View className="report-save-status warning">
          本局暂不可保存，请完成新闯关后再试
        </View>
      )}

      <View className="report-actions">
        <View className="cta report-primary" onClick={handleAgain}>
          <Text>再来一组</Text>
        </View>
        <View className="report-secondary" onClick={handlePoster}>
          <Text>生成海报</Text>
        </View>
      </View>
    </View>
  );
}
