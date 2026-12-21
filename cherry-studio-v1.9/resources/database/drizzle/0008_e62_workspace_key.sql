ALTER TABLE `sessions` ADD `workspace_key` text;--> statement-breakpoint
CREATE INDEX `idx_sessions_workspace` ON `sessions` (`workspace_key`);
