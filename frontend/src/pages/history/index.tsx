import { useEffect, useState } from "react";
import { Text, View } from "@tarojs/components";
import Taro from "@tarojs/taro";
import {
  getMyHistory,
  getStoredSession,
  loginWithWechat,
  type HistorySummary,
} from "../../services/api";
import "./index.scss";

const PAGE_SIZE = 20;

function formatDate(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "完成时间未知";
  return date.toLocaleString("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function HistoryPage() {
  const [signedIn, setSignedIn] = useState(Boolean(getStoredSession()));
  const [items, setItems] = useState<HistorySummary[]>([]);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  const loadPage = async (reset: boolean) => {
    if (reset) {
      setLoading(true);
      setErrorMessage("");
    } else {
      setLoadingMore(true);
    }
    try {
      const page = await getMyHistory(
        PAGE_SIZE,
        reset ? undefined : nextCursor || undefined,
      );
      setItems((previous) => reset ? page.items : [...previous, ...page.items]);
      setNextCursor(page.next_cursor);
    } catch (error) {
      const message = error instanceof Error ? error.message : "历史记录加载失败";
      setErrorMessage(message);
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  };

  useEffect(() => {
    if (getStoredSession()) void loadPage(true);
  }, []);

  const handleLogin = async () => {
    setLoading(true);
    setErrorMessage("");
    try {
      await loginWithWechat();
      setSignedIn(true);
      await loadPage(true);
    } catch (error) {
      const message = error instanceof Error ? error.message : "微信登录失败";
      setErrorMessage(message);
    } finally {
      setLoading(false);
    }
  };

  const openDetail = (historyId: string) => {
    Taro.navigateTo({
      url: `/pages/history/detail/index?historyId=${encodeURIComponent(historyId)}`,
    });
  };

  return (
    <View className="history-page">
      <View className="history-status">
        <Text>10:24</Text>
        <Text>◖ Wi-Fi ▰</Text>
      </View>
      <View className="history-nav">
        <Text className="history-back" onClick={() => Taro.navigateBack()}>‹</Text>
        <Text className="history-nav-title">闯关历史</Text>
        <Text>⋯</Text>
      </View>

      <View className="history-intro">
        <View className="history-star">★</View>
        <View>
          <Text className="history-intro-title">每一关，都是新进步</Text>
          <Text className="history-intro-subtitle">
            {getStoredSession()
              ? `已完成 ${getStoredSession()?.user.completed_quiz_count ?? 0} 局 · 累计获得 ${getStoredSession()?.user.total_xp ?? 0} XP`
              : "登录后保存并回看自己的学习报告"}
          </Text>
        </View>
      </View>

      {!signedIn ? (
        <View className="history-empty">
          <Text className="history-empty-title">登录后开启个人学习档案</Text>
          <Text className="history-empty-copy">
            游客仍可正常闯关；登录后完成的关卡会保存到这里。
          </Text>
          <View
            className={`history-button primary ${loading ? "disabled" : ""}`}
            onClick={!loading ? handleLogin : undefined}
          >
            {loading ? "正在连接微信..." : "微信登录"}
          </View>
          {errorMessage && <Text className="history-error">{errorMessage}</Text>}
        </View>
      ) : (
        <>
          <Text className="history-section-title">最近完成</Text>
          {loading && items.length === 0 && (
            <View className="history-empty">正在加载闯关历史...</View>
          )}
          {!loading && errorMessage && (
            <View className="history-empty">
              <Text className="history-error">{errorMessage}</Text>
              <View
                className="history-button secondary"
                onClick={() => void loadPage(true)}
              >
                重试
              </View>
            </View>
          )}
          {!loading && !errorMessage && items.length === 0 && (
            <View className="history-empty">
              <Text className="history-empty-title">还没有已保存的闯关</Text>
              <Text className="history-empty-copy">完成一局后，学习报告会出现在这里。</Text>
              <View
                className="history-button primary"
                onClick={() => Taro.reLaunch({ url: "/pages/index/index" })}
              >
                开始闯关
              </View>
            </View>
          )}
          {items.map((item) => (
            <View
              key={item.id}
              className="history-card"
              onClick={() => openDetail(item.id)}
            >
              <View className="history-card-head">
                <Text className="history-card-title">{item.title}</Text>
                <Text className="history-date">{formatDate(item.completed_at)}</Text>
              </View>
              <View className="history-chips">
                <Text className="history-chip">
                  答对 {item.correct_count} / {item.question_count}
                </Text>
                <Text className="history-chip">正确率 {item.accuracy}%</Text>
                <Text className="history-chip xp">+{item.xp_awarded} XP</Text>
              </View>
              <Text className="history-open">查看报告 ›</Text>
            </View>
          ))}
          {errorMessage && items.length > 0 && (
            <Text className="history-error">{errorMessage}</Text>
          )}
          {nextCursor && !loading && (
            <View
              className={`history-button secondary ${loadingMore ? "disabled" : ""}`}
              onClick={!loadingMore ? () => void loadPage(false) : undefined}
            >
              {loadingMore ? "正在加载..." : "加载更多"}
            </View>
          )}
        </>
      )}
      <Text className="history-footnote">仅展示已登录后保存的已完成闯关</Text>
    </View>
  );
}
