import re

# Read the file
with open(r'D:\MoodAlbum\server\index.js', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add friends and friend_mood_replies tables
content = content.replace(
    '''    created_at TEXT NOT NULL
  );
`);''',
    '''    created_at TEXT NOT NULL
  );

  CREATE TABLE IF NOT EXISTS friends (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    friend_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL,
    UNIQUE(user_id, friend_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (friend_id) REFERENCES users(id) ON DELETE CASCADE
  );

  CREATE TABLE IF NOT EXISTS friend_mood_replies (
    id TEXT PRIMARY KEY,
    mood_id TEXT NOT NULL,
    from_user_id TEXT NOT NULL,
    to_user_id TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    is_read INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (mood_id) REFERENCES moods(id) ON DELETE CASCADE,
    FOREIGN KEY (from_user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (to_user_id) REFERENCES users(id) ON DELETE CASCADE
  );
`);'''
)

# 2. Add CORS middleware
content = content.replace(
    '''const app = express();
app.use(express.json({ limit: "1mb" }));''',
    '''const app = express();
app.use(express.json({ limit: "1mb" }));
app.use((req, res, next) => {
  const origin = req.headers.origin || "*";
  res.setHeader("Access-Control-Allow-Origin", origin);
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type, Authorization");
  res.setHeader("Access-Control-Allow-Credentials", "true");
  if (req.method === "OPTIONS") {
    res.sendStatus(200);
    return;
  }
  next();
});'''
)

# 3. Update cookie functions to remove SameSite
content = content.replace(
    'return `${name}=${encodeURIComponent(value)}; Path=/; HttpOnly; SameSite=Lax; Max-Age=${maxAgeSeconds}`;',
    'return `${name}=${encodeURIComponent(value)}; Path=/; HttpOnly; Max-Age=${maxAgeSeconds}`;'
)
content = content.replace(
    'return `${name}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0`;',
    'return `${name}=; Path=/; HttpOnly; Max-Age=0`;'
)

# 4. Update readUserSessionPayload to support token auth
content = content.replace(
    '''function readUserSessionPayload(req) {
  const cookies = parseCookies(req.headers.cookie);
  const payload = verifySignedCookiePayload(cookies[USER_COOKIE]);
  if (!payload || payload.kind !== "user" || !payload.userId) {
    return null;
  }
  return payload;
}''',
    '''function readUserSessionPayload(req) {
  const authHeader = req.headers.authorization || "";
  if (authHeader.startsWith("Bearer ")) {
    const token = authHeader.slice(7);
    const payload = verifySignedCookiePayload(token);
    if (payload && payload.kind === "user" && payload.userId) {
      return payload;
    }
  }

  const cookies = parseCookies(req.headers.cookie);
  const payload = verifySignedCookiePayload(cookies[USER_COOKIE]);
  if (!payload || payload.kind !== "user" || !payload.userId) {
    return null;
  }
  return payload;
}'''
)

# 5. Update getUnreadReplyCount to include friend replies
content = content.replace(
    '''function getUnreadReplyCount(userId) {
  return db
    .prepare(`SELECT COUNT(*) AS count FROM mood_replies WHERE user_id = ? AND is_read = 0`)
    .get(userId).count;
}''',
    '''function getUnreadReplyCount(userId) {
  const adminCount = db
    .prepare(`SELECT COUNT(*) AS count FROM mood_replies WHERE user_id = ? AND is_read = 0`)
    .get(userId).count;
  const friendCount = db
    .prepare(`SELECT COUNT(*) AS count FROM friend_mood_replies WHERE to_user_id = ? AND is_read = 0`)
    .get(userId).count;
  return adminCount + friendCount;
}'''
)

# 6. Update getLatestReply to include friend replies
content = content.replace(
    '''function getLatestReply(userId) {
  const row = db
    .prepare(
      `
        SELECT mr.id, mr.mood_id, mr.user_id, mr.content, mr.created_at, mr.is_read, m.mood_key, m.label, m.icon
        FROM mood_replies mr
        JOIN moods m ON m.id = mr.mood_id
        WHERE mr.user_id = ?
        ORDER BY datetime(mr.created_at) DESC
        LIMIT 1
      `
    )
    .get(userId);

  if (!row) {
    return null;
  }

  return {
    id: row.id,
    moodId: row.mood_id,
    userId: row.user_id,
    content: row.content,
    createdAt: row.created_at,
    isRead: Boolean(row.is_read),
    moodKey: row.mood_key,
    moodLabel: row.label,
    moodIcon: row.icon,
  };
}''',
    '''function getLatestReply(userId) {
  const adminReply = db
    .prepare(
      `
        SELECT mr.id, mr.mood_id, mr.user_id, mr.content, mr.created_at, mr.is_read, m.mood_key, m.label, m.icon
        FROM mood_replies mr
        JOIN moods m ON m.id = mr.mood_id
        WHERE mr.user_id = ?
        ORDER BY datetime(mr.created_at) DESC
        LIMIT 1
      `
    )
    .get(userId);

  const friendReply = db
    .prepare(
      `
        SELECT fmr.id, fmr.mood_id, fmr.from_user_id, fmr.content, fmr.created_at, fmr.is_read, m.mood_key, m.label, m.icon, u.username
        FROM friend_mood_replies fmr
        JOIN moods m ON m.id = fmr.mood_id
        JOIN users u ON u.id = fmr.from_user_id
        WHERE fmr.to_user_id = ?
        ORDER BY datetime(fmr.created_at) DESC
        LIMIT 1
      `
    )
    .get(userId);

  let latest = null;
  if (adminReply && friendReply) {
    latest = new Date(adminReply.created_at) > new Date(friendReply.created_at) ? adminReply : friendReply;
  } else {
    latest = adminReply || friendReply;
  }

  if (!latest) {
    return null;
  }

  const isFriendReply = latest === friendReply;

  return {
    id: latest.id,
    moodId: latest.mood_id,
    userId: isFriendReply ? latest.from_user_id : latest.user_id,
    content: latest.content,
    createdAt: latest.created_at,
    isRead: Boolean(latest.is_read),
    moodKey: latest.mood_key,
    moodLabel: latest.label,
    moodIcon: latest.icon,
    source: isFriendReply ? "friend" : "admin",
    username: isFriendReply ? latest.username : undefined,
  };
}'''
)

# 7. Update session endpoint to return token
content = content.replace(
    '''app.get("/api/auth/session", (req, res) => {
  const user = restoreUserSession(req, res, { refresh: true });
  res.json({
    authenticated: Boolean(user),
    user: user ? { id: user.id, username: user.username } : null,
  });
});''',
    '''app.get("/api/auth/session", (req, res) => {
  const user = restoreUserSession(req, res, { refresh: true });
  const token = user ? createUserSessionCookie(user) : null;
  res.json({
    authenticated: Boolean(user),
    token,
    user: user ? { id: user.id, username: user.username } : null,
  });
});'''
)

# 8. Update register endpoint to return token
content = content.replace(
    '''  writeCookies(res, [setCookie(res, USER_COOKIE, createUserSessionCookie(user), USER_SESSION_SECONDS)]);
  res.status(201).json({
    authenticated: true,
    user: {
      id: user.id,
      username: user.username,
    },
  });
});''',
    '''  writeCookies(res, [setCookie(res, USER_COOKIE, createUserSessionCookie(user), USER_SESSION_SECONDS)]);
  const token = createUserSessionCookie(user);
  res.status(201).json({
    authenticated: true,
    token,
    user: {
      id: user.id,
      username: user.username,
    },
  });
});'''
)

# 9. Update login endpoint to return token
content = content.replace(
    '''  writeCookies(res, [setCookie(res, USER_COOKIE, createUserSessionCookie(user), USER_SESSION_SECONDS)]);
  res.json({
    authenticated: true,
    user: {
      id: user.id,
      username: user.username,
    },
  });
});''',
    '''  writeCookies(res, [setCookie(res, USER_COOKIE, createUserSessionCookie(user), USER_SESSION_SECONDS)]);
  const token = createUserSessionCookie(user);
  res.json({
    authenticated: true,
    token,
    user: {
      id: user.id,
      username: user.username,
    },
  });
});'''
)

# 10. Update moods API to include friend replies
content = content.replace(
    '''  const repliesByMood = getRepliesByMoodIds(rows.map((row) => row.id));
  res.json({
    items: rows.map((row) => serializeMood(row, repliesByMood[row.id] || [])),
  });
});''',
    '''  const moodIds = rows.map((row) => row.id);
  const repliesByMood = getRepliesByMoodIds(moodIds);

  if (moodIds.length > 0) {
    const placeholders = moodIds.map(() => "?").join(", ");
    const friendReplies = db.prepare(`
      SELECT fmr.id, fmr.mood_id, fmr.from_user_id, fmr.content, fmr.created_at, u.username
      FROM friend_mood_replies fmr
      JOIN users u ON u.id = fmr.from_user_id
      WHERE fmr.mood_id IN (${placeholders})
      ORDER BY datetime(fmr.created_at) DESC
    `).all(...moodIds);

    for (const reply of friendReplies) {
      if (!repliesByMood[reply.mood_id]) repliesByMood[reply.mood_id] = [];
      repliesByMood[reply.mood_id].push({
        id: reply.id,
        userId: reply.from_user_id,
        content: reply.content,
        createdAt: reply.created_at,
        source: "friend",
        isRead: false,
        username: reply.username,
      });
    }
  }

  res.json({
    items: rows.map((row) => serializeMood(row, repliesByMood[row.id] || [])),
  });
});'''
)

# 11. Add friend APIs after update stream endpoint
content = content.replace(
    '''  res.on("close", () => {
    clearInterval(keepAlive);
    updateClients.delete(res);
  });
});

app.post("/api/replies/read",''',
    '''  res.on("close", () => {
    clearInterval(keepAlive);
    updateClients.delete(res);
  });
});

app.get("/api/friends", requireUser, (req, res) => {
  const rows = db.prepare(`
    SELECT f.id, f.friend_id, f.status, f.created_at, u.username
    FROM friends f
    JOIN users u ON u.id = f.friend_id
    WHERE f.user_id = ? AND f.status = 'accepted'
    ORDER BY datetime(f.created_at) DESC
  `).all(req.user.id);

  const pendingRows = db.prepare(`
    SELECT f.id, f.user_id AS requester_id, f.created_at, u.username
    FROM friends f
    JOIN users u ON u.id = f.user_id
    WHERE f.friend_id = ? AND f.status = 'pending'
    ORDER BY datetime(f.created_at) DESC
  `).all(req.user.id);

  res.json({
    friends: rows.map(r => ({ id: r.id, friendId: r.friend_id, username: r.username, createdAt: r.created_at })),
    pendingRequests: pendingRows.map(r => ({ id: r.id, requesterId: r.requester_id, username: r.username, createdAt: r.created_at })),
  });
});

app.post("/api/friends/add", requireUser, (req, res) => {
  const username = normalizeUsername(req.body?.username);
  if (!username) {
    res.status(400).json({ error: "请输入用户名。" });
    return;
  }

  if (username === req.user.username) {
    res.status(400).json({ error: "不能添加自己为亲朋。" });
    return;
  }

  const friend = getUserByUsername(username);
  if (!friend) {
    res.status(404).json({ error: "没有找到这个用户。" });
    return;
  }

  const existing = db.prepare(`
    SELECT id, status FROM friends
    WHERE (user_id = ? AND friend_id = ?) OR (user_id = ? AND friend_id = ?)
  `).get(req.user.id, friend.id, friend.id, req.user.id);

  if (existing) {
    if (existing.status === 'accepted') {
      res.status(409).json({ error: "已经是亲朋了。" });
    } else {
      res.status(409).json({ error: "已经发送过亲朋请求了。" });
    }
    return;
  }

  const id = randomId();
  db.prepare(`
    INSERT INTO friends (id, user_id, friend_id, status, created_at)
    VALUES (?, ?, ?, 'pending', ?)
  `).run(id, req.user.id, friend.id, nowIso());

  res.status(201).json({ ok: true, message: "亲朋请求已发送。" });
});

app.post("/api/friends/accept", requireUser, (req, res) => {
  const requestId = req.body?.requestId;
  if (!requestId) {
    res.status(400).json({ error: "请提供请求ID。" });
    return;
  }

  const request = db.prepare(`
    SELECT id, user_id, friend_id FROM friends
    WHERE id = ? AND friend_id = ? AND status = 'pending'
  `).get(requestId, req.user.id);

  if (!request) {
    res.status(404).json({ error: "没有找到这个亲朋请求。" });
    return;
  }

  db.prepare(`UPDATE friends SET status = 'accepted' WHERE id = ?`).run(requestId);

  const reverseId = randomId();
  db.prepare(`
    INSERT OR IGNORE INTO friends (id, user_id, friend_id, status, created_at)
    VALUES (?, ?, ?, 'accepted', ?)
  `).run(reverseId, req.user.id, request.user_id, nowIso());

  res.json({ ok: true });
});

app.post("/api/friends/reject", requireUser, (req, res) => {
  const requestId = req.body?.requestId;
  if (!requestId) {
    res.status(400).json({ error: "请提供请求ID。" });
    return;
  }

  db.prepare(`
    DELETE FROM friends WHERE id = ? AND friend_id = ? AND status = 'pending'
  `).run(requestId, req.user.id);

  res.json({ ok: true });
});

app.delete("/api/friends/:id", requireUser, (req, res) => {
  const result = db.prepare(`
    DELETE FROM friends WHERE id = ? AND user_id = ?
  `).run(req.params.id, req.user.id);

  if (!result.changes) {
    res.status(404).json({ error: "没有找到这个亲朋。" });
    return;
  }

  db.prepare(`
    DELETE FROM friends WHERE user_id = ? AND friend_id = ?
  `).run(req.user.id, req.params.id);

  res.json({ ok: true });
});

app.get("/api/friends/:friendId/moods", requireUser, (req, res) => {
  const friendId = req.params.friendId;

  const friendship = db.prepare(`
    SELECT id FROM friends WHERE user_id = ? AND friend_id = ? AND status = 'accepted'
  `).get(req.user.id, friendId);

  if (!friendship) {
    res.status(403).json({ error: "你们还不是亲朋。" });
    return;
  }

  const rows = db.prepare(`
    SELECT id, user_id, mood_key, label, icon, created_at, replied_at, reply_status
    FROM moods WHERE user_id = ?
    ORDER BY datetime(created_at) DESC LIMIT 10
  `).all(friendId);

  const friendReplies = db.prepare(`
    SELECT mr.id, mr.mood_id, mr.from_user_id, mr.content, mr.created_at, u.username
    FROM friend_mood_replies mr
    JOIN users u ON u.id = mr.from_user_id
    WHERE mr.mood_id IN (${rows.map(() => '?').join(',')})
      AND ((mr.from_user_id = ? AND mr.to_user_id = ?) OR (mr.from_user_id = ? AND mr.to_user_id = ?))
    ORDER BY datetime(mr.created_at) DESC
  `).all(...rows.map(r => r.id), req.user.id, friendId, friendId, req.user.id);

  const repliesByMood = {};
  for (const reply of friendReplies) {
    if (!repliesByMood[reply.mood_id]) repliesByMood[reply.mood_id] = [];
    repliesByMood[reply.mood_id].push({
      id: reply.id,
      fromUserId: reply.from_user_id,
      username: reply.username,
      content: reply.content,
      createdAt: reply.created_at,
    });
  }

  const friendUser = getUserById(friendId);

  res.json({
    friend: { id: friendId, username: friendUser?.username },
    moods: rows.map(r => ({
      id: r.id,
      moodKey: r.mood_key,
      label: r.label,
      icon: r.icon,
      createdAt: r.created_at,
      replies: repliesByMood[r.id] || [],
    })),
  });
});

app.post("/api/friends/:friendId/moods/:moodId/reply", requireUser, (req, res) => {
  const friendId = req.params.friendId;
  const moodId = req.params.moodId;
  const content = String(req.body?.content || "").trim();

  if (!content) {
    res.status(400).json({ error: "请输入回复内容。" });
    return;
  }

  const friendship = db.prepare(`
    SELECT id FROM friends WHERE user_id = ? AND friend_id = ? AND status = 'accepted'
  `).get(req.user.id, friendId);

  if (!friendship) {
    res.status(403).json({ error: "你们还不是亲朋。" });
    return;
  }

  const mood = db.prepare(`SELECT id FROM moods WHERE id = ? AND user_id = ?`).get(moodId, friendId);
  if (!mood) {
    res.status(404).json({ error: "没有找到这条心情。" });
    return;
  }

  const id = randomId();
  db.prepare(`
    INSERT INTO friend_mood_replies (id, mood_id, from_user_id, to_user_id, content, created_at, is_read)
    VALUES (?, ?, ?, ?, ?, ?, 0)
  `).run(id, moodId, req.user.id, friendId, content.slice(0, 240), nowIso());

  res.status(201).json({
    reply: {
      id,
      fromUserId: req.user.id,
      username: req.user.username,
      content: content.slice(0, 240),
      createdAt: nowIso(),
    },
  });
});

app.post("/api/replies/read",'''
)

# Write the modified content
with open(r'D:\MoodAlbum\server\index.js', 'w', encoding='utf-8') as f:
    f.write(content)

print("Server changes applied successfully")
