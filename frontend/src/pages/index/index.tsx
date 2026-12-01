import { useEffect, useState } from "react";
import { Textarea, Text, View } from "@tarojs/components";
import Taro from "@tarojs/taro";
import {
  generateQuizAsync,
  getMyProfile,
  getStoredSession,
  pollQuizTask,
  type UserProfile,
} from "../../services/api";
import "./index.scss";

export default function IndexPage() {
  const [inputValue, setInputValue] = useState("");
  const [loadingText, setLoadingText] = useState("");
  const [profile, setProfile] = useState<UserProfile | null>(
    getStoredSession()?.user || null,
  );

  useEffect(() => {
    if (!getStoredSession()) return;
    getMyProfile()
      .then(setProfile)
      .catch(() => setProfile(getStoredSession()?.user || null));
  }, []);

  const openProfile = () => {
    Taro.navigateTo({ url: "/pages/profile/index" });
  };

  const handleGenerate = async () => {
    const topic = inputValue.trim();
    if (!topic) {
      Taro.showToast({ title: "请输入学习内容", icon: "none" });
      return;
    }
    if (topic.length > 2000) {
      Taro.showToast({ title: "学习内容不能超过2000字", icon: "none" });
      return;
    }

    setLoadingText("正在创建任务...");
    try {
      const { task_id } = await generateQuizAsync(topic, 5);
      setLoadingText("AI 正在联网搜索并生成题目...");
      const quizData = await pollQuizTask(task_id, (status) => {
        if (status === "running") setLoadingText("AI 正在生成题目...");
      });
      Taro.navigateTo({
        url: `/pages/quiz/index?quizData=${encodeURIComponent(JSON.stringify(quizData))}`,
      });
    } catch (error) {
      const message = error instanceof Error ? error.message : "生成失败，请重试";
      Taro.showToast({ title: message, icon: "none", duration: 3000 });
    } finally {
      setLoadingText("");
    }
  };

  return (
    <View className="home-page">
      <View className="status-bar">
        <Text>09:41</Text>
        <Text>4G · 100%</Text>
      </View>
      <View className="top-bar" onClick={openProfile}>
        <View className="hello">
          <View className="tiny-avatar">★</View>
          <Text>{profile ? "星际学习者" : "游客体验 · 登录保存"}</Text>
        </View>
        <View className="xp-badge">{profile ? `${profile.total_xp} XP` : "我的 ›"}</View>
      </View>
      <Text className="page-title">今天想闯哪一关?</Text>
      <View className="input-heading">
        <View className="input-tag">输入你想学的内容</View>
        <View className="star-mascot">
          <View className="star-face">•ᴗ•</View>
        </View>
      </View>
      <Textarea
        className="input-box"
        value={inputValue}
        maxlength={2000}
        placeholder={"例如：RAG 和传统搜索有什么区别？\n我想顺便搞懂向量数据库是怎么配合工作的。\n最好通过闯关题帮我记住重点。"}
        onInput={(event) => setInputValue(event.detail.value)}
      />
      <View className={`cta generate-cta ${loadingText ? "is-loading" : ""}`} onClick={!loadingText ? handleGenerate : undefined}>
        <Text>{loadingText ? `→ ${loadingText}` : "→ 开始生成题目"}</Text>
      </View>
      <View className="hint-grid">
        <View className="hint-card">
          <View className="hint-check">✓</View>
          <View>
            <Text className="hint-title">RAG 基础概念</Text>
            <Text className="hint-desc">检索 / 向量库 / 生成</Text>
          </View>
        </View>
        <View className="hint-card">
          <View className="hint-check">✓</View>
          <View>
            <Text className="hint-title">提示词工程</Text>
            <Text className="hint-desc">角色 / 约束 / 输出格式</Text>
          </View>
        </View>
      </View>
    </View>
  );
}
