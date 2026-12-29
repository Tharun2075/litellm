SET LOCAL lock_timeout = '10s';

CREATE TABLE IF NOT EXISTS "LiteLLM_KeyRole" (
    "token" TEXT NOT NULL REFERENCES "LiteLLM_VerificationToken"("token") ON DELETE CASCADE ON UPDATE CASCADE,
    "role_id" TEXT NOT NULL REFERENCES "LiteLLM_Role"("role_id") ON DELETE RESTRICT ON UPDATE CASCADE,
    "assigned_by" TEXT NOT NULL,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "LiteLLM_KeyRole_pkey" PRIMARY KEY ("token", "role_id")
);

CREATE INDEX IF NOT EXISTS "LiteLLM_KeyRole_role_id_idx" ON "LiteLLM_KeyRole"("role_id");
