import { useEffect, useState } from "react";
import { Text, View } from "@tarojs/components";
import Taro from "@tarojs/taro";
import {
  deleteAccount,
  getMyProfile,
  getStoredSession,
  loginAsTestGuest,
  loginWithWechat,
  logout,
  type UserProfile,
} from "../../services/api";
import "./index.scss";

export default function ProfilePage() {
  const [profile, setProfile] = useState<UserProfile | null>(
    getStoredSession()?.user || null,
  );
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!getStoredSession()) return;
    getMyProfile()
      .then(setProfile)
      .catch((error: unknown) => {
        const message = error instanceof Error ? error.message : "用户资料加载失败";
        Taro.showToast({ title: message, icon: "none" });
      });
  }, []);

  const handleLogin = async () => {
    setLoading(true);
    try {
      const session = await loginWithWechat();
      setProfile(session.user);
      setProfile(await getMyProfile());
      Taro.showToast({ title: "登录成功", icon: "success" });
    } catch (error) {
      const message = error instanceof Error ? error.message : "微信登录失败";
      Taro.showToast({ title: message, icon: "none" });
    } finally {
      setLoading(false);
    }
  };

  const handleTestLogin = async () => {
    setLoading(true);
    try {
      const session = await loginAsTestGuest();
      setProfile(session.user);
      setProfile(await getMyProfile());
      Taro.showToast({ title: "测试账号登录成功", icon: "success" });
    } catch (error) {
      const message = error instanceof Error ? error.message : "测试登录失败";
      Taro.showToast({ title: message, icon: "none" });
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    const result = await Taro.showModal({
      title: "退出登录",
      content: "退出后仍可继续以游客身份闯关。",
      confirmText: "退出",
      cancelText: "取消",
    });
    if (!result.confirm) return;

    setLoading(true);
    try {
      await logout();
      setProfile(null);
      Taro.showToast({ title: "已退出登录", icon: "success" });
    } catch (error) {
      const message = error instanceof Error ? error.message : "退出失败，请重试";
      Taro.showToast({ title: message, icon: "none" });
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteAccount = async () => {
    const result = await Taro.showModal({
      title: "永久删除账号？",
      content: "账号资料、经验值和全部闯关历史都会被永久删除，且无法恢复。",
      confirmText: "永久删除",
      confirmColor: "#c33b35",
      cancelText: "取消",
    });
    if (!result.confirm) return;

    setLoading(true);
    try {
      await deleteAccount();
      setProfile(null);
      Taro.showToast({ title: "账号及记录已删除", icon: "success" });
      setTimeout(() => Taro.reLaunch({ url: "/pages/index/index" }), 500);
    } catch (error) {
      const message = error instanceof Error ? error.message : "删除失败，请重试";
      Taro.showToast({ title: message, icon: "none" });
    } finally {
      setLoading(false);
    }
  };

  const openHistory = () => {
    if (!profile) {
      Taro.showToast({ title: "登录后可查看闯关历史", icon: "none" });
      return;
    }
    Taro.navigateTo({ url: "/pages/history/index" });
  };

  return (
    <View className="profile-page">
      <View className="profile-status">
        <Text>10:24</Text>
        <Text>◖ Wi-Fi ▰</Text>
      </View>
      <View className="profile-nav">
        <Text className="profile-back" onClick={() => Taro.navigateBack()}>‹</Text>
        <Text className="profile-nav-title">我的星际基地</Text>
        <Text>⋯</Text>
      </View>

      <View className="profile-card identity-card">
        <View className="profile-identity">
          <View className="profile-star">★</View>
          <View>
            <Text className="profile-name">
              {profile ? "星际学习者" : "游客体验"}
            </Text>
            <Text className="profile-subtitle">
              {profile ? "微信账号已连接" : "登录后保存学习记录"}
            </Text>
          </View>
        </View>
        <View className="profile-xp">
          <Text>累计经验值</Text>
          <Text className="profile-xp-value">
            {profile ? `${profile.total_xp} XP ⭐` : "登录后累计"}
          </Text>
        </View>
      </View>

      <View className="profile-stats">
        <View className="profile-stat">
          <Text className="profile-stat-value">
            {profile?.completed_quiz_count ?? "—"}
          </Text>
          <Text className="profile-stat-label">已完成闯关</Text>
        </View>
        <View className="profile-stat">
          <Text className="profile-stat-value">
            {profile ? profile.total_xp : "—"}
          </Text>
          <Text className="profile-stat-label">累计 XP</Text>
        </View>
      </View>

      <Text className="profile-section-title">学习记录</Text>
      <View className="profile-card profile-menu" onClick={openHistory}>
        <View className="profile-menu-icon">▤</View>
        <View className="profile-menu-copy">
          <Text className="profile-menu-title">我的闯关历史</Text>
          <Text className="profile-menu-subtitle">回看每一局的成绩与学习报告</Text>
        </View>
        <Text className="profile-chevron">›</Text>
      </View>

      {profile ? (
        <>
          <Text className="profile-section-title">账号管理</Text>
          <View
            className={`profile-button secondary ${loading ? "disabled" : ""}`}
            onClick={!loading ? handleLogout : undefined}
          >
            退出登录
          </View>
          <View
            className={`profile-button danger ${loading ? "disabled" : ""}`}
            onClick={!loading ? handleDeleteAccount : undefined}
          >
            永久删除账号与学习记录
          </View>
          <Text className="profile-footnote">
            删除后，个人资料和全部闯关历史不可恢复
          </Text>
        </>
      ) : (
        <>
          <View
            className={`profile-button primary ${loading ? "disabled" : ""}`}
            onClick={!loading ? handleLogin : undefined}
          >
            {loading ? "正在连接微信..." : "微信登录并保存记录"}
          </View>
          {process.env.NODE_ENV === "development" && (
            <View
              className={`profile-button secondary ${loading ? "disabled" : ""}`}
              onClick={!loading ? handleTestLogin : undefined}
            >
              {loading ? "正在登录..." : "访客测试登录（开发）"}
            </View>
          )}
        </>
      )}
    </View>
  );
}
