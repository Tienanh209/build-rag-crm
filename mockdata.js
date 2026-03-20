defaultAssistantText = "Hello! How can I help you today?";

const messages = [
  {
    id: 1,
    conversation_id: 1,
    role: "assistant",
    text: defaultAssistantText,
  },
  {
    id: 2,
    conversation_id: 1,
    role: "user",
    text: "hiii",
  },
  {
    id: 3,
    conversation_id: 1,
    role: "assistant",
    text: "Hi there! 👋 Is there anything I can assist you with today?",
  },
];

const conversations = [
  {
    id: 1,
    user_id: 1,
    title: "Conservation 1",
    date: formatDate(),
  },
  {
    id: 2,
    user_id: 2,
    title: "Conservation 2",
    date: formatDate(),
  },
  {
    id: 3,
    user_id: 3,
    title: "Conservation 3",
    date: formatDate(),
  },
];

// CREATE TABLE conversations (
//   id INTEGER PRIMARY KEY AUTOINCREMENT,
//   user_id INTERGER,
//   title TEXT,
//   created_at DATETIME DEFAULT CURRENT_TIMESTAMP
// FOREIGN KEY (user_id) REFERENCES user(id)
// );

// CREATE TABLE messages (
//   id INTEGER PRIMARY KEY AUTOINCREMENT,
//   conversation_id INTEGER,
//   role TEXT,
//   text TEXT,
//   created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
//   FOREIGN KEY (conversation_id) REFERENCES conversations(id)
// );
