CREATE TABLE IF NOT EXISTS "users" (
	"id"	INTEGER,
	"login_id"	TEXT NOT NULL UNIQUE,
	"password"	TEXT NOT NULL,
	"real_name"	TEXT NOT NULL,
	"accepted"	INTEGER NOT NULL,
	"type"	INTEGER NOT NULL,
	"grade"	INTEGER,
	"class_no"	INTEGER,
	"student_no"	INTEGER,
	"graduate_entrance_year"	INTEGER,
	"admin"	INTEGER NOT NULL,
	PRIMARY KEY("id" AUTOINCREMENT)
);
CREATE TABLE IF NOT EXISTS "user_extras" (
	"user_id"	INTEGER,
	"key"	TEXT,
	"value"	TEXT,
	FOREIGN KEY("user_id") REFERENCES "users"("id") ON DELETE CASCADE,
	PRIMARY KEY("user_id","key")
);
CREATE TABLE IF NOT EXISTS "user_agree_logs" (
	"user_id"	INTEGER NOT NULL,
	"type"	TEXT NOT NULL,
	"agree"	INTEGER NOT NULL,
	"time"	INTEGER NOT NULL,
	FOREIGN KEY("user_id") REFERENCES "users"("id") ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS "withdraw_resignup_block" (
	"user"	TEXT NOT NULL,
	"expired"	INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS "visits" (
	"date"	INTEGER,
	"value"	INTEGER NOT NULL,
	PRIMARY KEY("date")
);
CREATE TABLE IF NOT EXISTS "user_agrees" (
	"user_id"	INTEGER,
	"type"	INTEGER,
	"agree"	INTEGER NOT NULL,
	FOREIGN KEY("user_id") REFERENCES "users"("id") ON DELETE CASCADE,
	PRIMARY KEY("type","user_id")
);