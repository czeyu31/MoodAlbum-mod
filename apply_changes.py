import re

# Read the file
with open(r'D:\MoodAlbum\src\App.jsx', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add friend-related imports and state
content = content.replace(
    'const LAST_USERNAME_KEY = "family-care-last-username";',
    'const LAST_USERNAME_KEY = "family-care-last-username";\nconst AUTH_TOKEN_KEY = "family-care-auth-token";'
)

# 2. Add friend state variables
content = content.replace(
    'const [moodItems, setMoodItems] = useState([]);',
    'const [showFriendPage, setShowFriendPage] = useState(false);\n  const [friendPageTarget, setFriendPageTarget] = useState(null);\n  const [moodItems, setMoodItems] = useState([]);\n  const [dismissedReplyId, setDismissedReplyId] = useState("");'
)

# 3. Make username clickable
content = content.replace(
    '<div className="user-chip">\n                <IllustrationIcon name="clover" className="inline-art-icon" />\n                <span>{user?.username}</span>\n              </div>',
    '<button type="button" className="user-chip" onClick={() => { setFriendPageTarget(null); setShowFriendPage(true); }}>\n                <IllustrationIcon name="clover" className="inline-art-icon" />\n                <span>{user?.username}</span>\n              </button>'
)

# 4. Add friend page rendering
content = content.replace(
    '{toastMood ? <MoodToast mood={toastMood} /> : null}\n    </div>\n  );\n}',
    '{toastMood ? <MoodToast mood={toastMood} /> : null}\n\n      {showFriendPage ? (\n        <FriendPage\n          user={user}\n          target={friendPageTarget}\n          onBack={() => { setShowFriendPage(false); setFriendPageTarget(null); }}\n          onUnauthorized={onUnauthorized}\n        />\n      ) : null}\n    </div>\n  );\n}'
)

# 5. Update MoodTab signature and latest reply card
content = content.replace(
    'function MoodTab({\n  moodItems,\n  latestReply,\n  unreadCount,\n  customMoods,\n  showCustomMoodPanel,\n  setShowCustomMoodPanel,\n  customMoodForm,\n  setCustomMoodForm,\n  moodSubmitting,\n  onSubmitMood,\n  onSubmitCustomMood,\n  onCreateCustomMood,\n  onDeleteCustomMood,\n}) {',
    'function MoodTab({\n  moodItems,\n  latestReply,\n  unreadCount,\n  customMoods,\n  showCustomMoodPanel,\n  setShowCustomMoodPanel,\n  customMoodForm,\n  setCustomMoodForm,\n  moodSubmitting,\n  onSubmitMood,\n  onSubmitCustomMood,\n  onCreateCustomMood,\n  onDeleteCustomMood,\n  dismissedReplyId,\n  onDismissReply,\n}) {'
)

# 6. Update latest reply banner to be clickable
content = content.replace(
    '{latestReply ? (\n        <section className={`banner ${unreadCount > 0 ? "is-unread" : ""}`}>',
    '{latestReply && latestReply.id !== dismissedReplyId ? (\n        <section className={`banner ${unreadCount > 0 ? "is-unread" : ""}`} style={{ cursor: "pointer" }} onClick={() => {\n          const el = document.querySelector(`[data-mood-id="${latestReply.moodId}"]`);\n          if (el) {\n            el.scrollIntoView({ behavior: "smooth", block: "center" });\n            el.classList.add("highlight-mood");\n            setTimeout(() => el.classList.remove("highlight-mood"), 2000);\n          }\n          onDismissReply(latestReply.id);\n        }}>'
)

# 7. Add "click to view" hint
content = content.replace(
    '<span>最新回复</span>\n              </div>',
    '<span>最新回复</span>\n                <span style={{ fontSize: 12, opacity: 0.7 }}>点击查看详情</span>\n              </div>'
)

# 8. Update MoodTab call to include new props
content = content.replace(
    'onDeleteCustomMood={deleteCustomMood}\n            />',
    'onDeleteCustomMood={deleteCustomMood}\n              dismissedReplyId={dismissedReplyId}\n              onDismissReply={setDismissedReplyId}\n            />'
)

# 9. Add data-mood-id to mood cards
content = content.replace(
    '<article className="list-card" key={item.id}>',
    '<article className="list-card" key={item.id} data-mood-id={item.id}>'
)

# 10. Update getReplyBadge to check for replies
content = content.replace(
    'function getReplyBadge(state) {\n  if (state === "replied" || state === "read") {\n    return { tone: "replied", label: "已读" };\n  }',
    'function getReplyBadge(state, replies) {\n  if (replies && replies.length > 0) {\n    return { tone: "replied", label: "已回复" };\n  }\n  if (state === "replied" || state === "read") {\n    return { tone: "replied", label: "已读" };\n  }'
)

# 11. Update getReplyBadge calls to include replies
content = content.replace(
    '{getReplyBadge(item.replyStatus).label}',
    '{getReplyBadge(item.replyStatus, item.replies).label}'
)
content = content.replace(
    'className={`status-pill ${getReplyBadge(item.replyStatus).tone}`}',
    'className={`status-pill ${getReplyBadge(item.replyStatus, item.replies).tone}`}'
)

# 12. Update api function for token auth
content = content.replace(
    'async function api(url, options = {}) {\n  const response = await fetch(url, {\n    credentials: "same-origin",',
    'async function api(url, options = {}) {\n  const fullUrl = url.startsWith("http") ? url : API_BASE + url;\n  const token = window.localStorage.getItem(AUTH_TOKEN_KEY);\n  const headers = {\n    "Content-Type": "application/json",\n    ...(options.headers || {}),\n  };\n  if (token) {\n    headers["Authorization"] = `Bearer ${token}`;\n  }\n  const response = await fetch(fullUrl, {\n    credentials: "omit",\n    headers,'
)

# Remove duplicate headers in api function
content = content.replace(
    'credentials: "omit",\n    headers,\n    headers: {\n      "Content-Type": "application/json",\n      ...(options.headers || {}),\n    },',
    'credentials: "omit",\n    headers,'
)

# 13. Update submitAuth to store token
content = content.replace(
    'window.localStorage.setItem(LAST_USERNAME_KEY, result.user?.username || form.username.trim());\n      setAuthenticated(true);',
    'if (result.token) {\n        window.localStorage.setItem(AUTH_TOKEN_KEY, result.token);\n      }\n      window.localStorage.setItem(LAST_USERNAME_KEY, result.user?.username || form.username.trim());\n      setAuthenticated(true);'
)

# 14. Update logout to clear token
content = content.replace(
    '} finally {\n      setAuthenticated(false);\n      setUser(null);\n      setBusy("");\n    }\n  }',
    '} finally {\n      window.localStorage.removeItem(AUTH_TOKEN_KEY);\n      setAuthenticated(false);\n      setUser(null);\n      setBusy("");\n    }\n  }'
)

# 15. Update handleUnauthorized to clear token
content = content.replace(
    'function handleUnauthorized() {\n    setAuthenticated(false);',
    'function handleUnauthorized() {\n    window.localStorage.removeItem(AUTH_TOKEN_KEY);\n    setAuthenticated(false);'
)

# 16. Update checkSession to store token
content = content.replace(
    'if (result.user?.username) {\n        window.localStorage.setItem(LAST_USERNAME_KEY, result.user.username);\n      }\n      setAuthenticated(Boolean(result.authenticated));',
    'if (result.token) {\n        window.localStorage.setItem(AUTH_TOKEN_KEY, result.token);\n      }\n      if (result.user?.username) {\n        window.localStorage.setItem(LAST_USERNAME_KEY, result.user.username);\n      }\n      setAuthenticated(Boolean(result.authenticated));'
)

# 17. Update EventSource
content = content.replace(
    'const stream = new EventSource("/api/app/update/stream");',
    'const stream = new EventSource(API_BASE + "/api/app/update/stream", { withCredentials: true });'
)

# Write the modified content
with open(r'D:\MoodAlbum\src\App.jsx', 'w', encoding='utf-8') as f:
    f.write(content)

print("Changes applied successfully")
