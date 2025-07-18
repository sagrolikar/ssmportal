import { pgTable, text, serial, integer, boolean } from "drizzle-orm/pg-core";
import { createInsertSchema } from "drizzle-zod";
import { z } from "zod";

export const teachers = pgTable("teachers", {
  id: serial("id").primaryKey(),
  name: text("name").notNull(),
  subject: text("subject").notNull(),
  dailyHours: integer("daily_hours").notNull().default(0),
  currentHours: integer("current_hours").notNull().default(0),
  isOnLeave: boolean("is_on_leave").notNull().default(false),
  isPresent: boolean("is_present").notNull().default(true),
});

export const scheduleAssignments = pgTable("schedule_assignments", {
  id: serial("id").primaryKey(),
  teacherId: integer("teacher_id").notNull(),
  assignedHours: integer("assigned_hours").notNull(),
  originalTeacherId: integer("original_teacher_id"),
  date: text("date").notNull(),
  subject: text("subject").notNull(),
});

export const assessments = pgTable("assessments", {
  id: serial("id").primaryKey(),
  teacherId: integer("teacher_id").notNull(),
  title: text("title").notNull(),
  subject: text("subject").notNull(),
  grade: text("grade").notNull(),
  isAssigned: boolean("is_assigned").notNull().default(false),
});

export const insertTeacherSchema = createInsertSchema(teachers).pick({
  name: true,
  subject: true,
  dailyHours: true,
  currentHours: true,
  isOnLeave: true,
  isPresent: true,
});

export const insertScheduleAssignmentSchema = createInsertSchema(scheduleAssignments).pick({
  teacherId: true,
  assignedHours: true,
  originalTeacherId: true,
  date: true,
  subject: true,
});

export const insertAssessmentSchema = createInsertSchema(assessments).pick({
  teacherId: true,
  title: true,
  subject: true,
  grade: true,
  isAssigned: true,
});

export type Teacher = typeof teachers.$inferSelect;
export type InsertTeacher = z.infer<typeof insertTeacherSchema>;
export type ScheduleAssignment = typeof scheduleAssignments.$inferSelect;
export type InsertScheduleAssignment = z.infer<typeof insertScheduleAssignmentSchema>;
export type Assessment = typeof assessments.$inferSelect;
export type InsertAssessment = z.infer<typeof insertAssessmentSchema>;
