import type { Express } from "express";
import { createServer, type Server } from "http";
import { storage } from "./storage";
import { z } from "zod";

export async function registerRoutes(app: Express): Promise<Server> {
  // Get all teachers
  app.get("/api/teachers", async (req, res) => {
    try {
      const teachers = await storage.getAllTeachers();
      res.json(teachers);
    } catch (error) {
      res.status(500).json({ message: "Failed to fetch teachers" });
    }
  });

  // Get teachers on leave
  app.get("/api/teachers/on-leave", async (req, res) => {
    try {
      const teachers = await storage.getTeachersOnLeave();
      res.json(teachers);
    } catch (error) {
      res.status(500).json({ message: "Failed to fetch teachers on leave" });
    }
  });

  // Get available teachers (less than 4 hours)
  app.get("/api/teachers/available", async (req, res) => {
    try {
      const teachers = await storage.getAvailableTeachers();
      res.json(teachers);
    } catch (error) {
      res.status(500).json({ message: "Failed to fetch available teachers" });
    }
  });

  // Generate schedule redistribution
  app.post("/api/schedule/generate", async (req, res) => {
    try {
      const { selectedTeacherIds, date } = req.body;
      
      if (!selectedTeacherIds || !Array.isArray(selectedTeacherIds)) {
        return res.status(400).json({ message: "Invalid teacher selection" });
      }

      const today = date || new Date().toISOString().split('T')[0];
      
      // Clear existing assignments for today
      await storage.clearScheduleAssignments(today);
      
      // Get selected teachers and available teachers
      const selectedTeachers = [];
      for (const id of selectedTeacherIds) {
        const teacher = await storage.getTeacher(id);
        if (teacher && teacher.isOnLeave) {
          selectedTeachers.push(teacher);
        }
      }
      
      const availableTeachers = await storage.getAvailableTeachers();
      
      if (availableTeachers.length === 0) {
        return res.status(400).json({ message: "No available teachers to redistribute hours" });
      }
      
      // Calculate total hours to redistribute
      const totalHoursToRedistribute = selectedTeachers.reduce(
        (sum, teacher) => sum + teacher.dailyHours, 0
      );
      
      // Distribute hours among available teachers
      const assignments = [];
      const availableAssessments = await storage.getAssessments();
      let assessmentIndex = 0;
      
      for (let i = 0; i < selectedTeachers.length; i++) {
        const selectedTeacher = selectedTeachers[i];
        const availableTeacher = availableTeachers[i % availableTeachers.length];
        
        // Create schedule assignment
        const assignment = await storage.createScheduleAssignment({
          teacherId: availableTeacher.id,
          assignedHours: selectedTeacher.dailyHours,
          originalTeacherId: selectedTeacher.id,
          date: today,
          subject: selectedTeacher.subject,
        });
        
        assignments.push(assignment);
        
        // Update teacher's current hours
        await storage.updateTeacher(availableTeacher.id, {
          currentHours: availableTeacher.currentHours + selectedTeacher.dailyHours
        });
        
        // Assign assessment if available
        if (assessmentIndex < availableAssessments.length) {
          const assessment = availableAssessments[assessmentIndex];
          await storage.assignAssessmentToTeacher(assessment.id, availableTeacher.id);
          assessmentIndex++;
        }
      }
      
      // Get updated data for response
      const updatedTeachers = await storage.getAllTeachers();
      const assignedAssessments = await storage.getAssessments();
      
      res.json({
        assignments,
        updatedTeachers,
        assignedAssessments: assignedAssessments.filter(a => a.isAssigned),
        totalHoursRedistributed: totalHoursToRedistribute,
      });
      
    } catch (error) {
      console.error("Schedule generation error:", error);
      res.status(500).json({ message: "Failed to generate schedule" });
    }
  });

  // Get schedule assignments for a date
  app.get("/api/schedule/:date", async (req, res) => {
    try {
      const { date } = req.params;
      const assignments = await storage.getScheduleAssignments(date);
      res.json(assignments);
    } catch (error) {
      res.status(500).json({ message: "Failed to fetch schedule assignments" });
    }
  });

  // Get assessments
  app.get("/api/assessments", async (req, res) => {
    try {
      const assessments = await storage.getAssessments();
      res.json(assessments);
    } catch (error) {
      res.status(500).json({ message: "Failed to fetch assessments" });
    }
  });

  // Get assigned assessments for a teacher
  app.get("/api/assessments/teacher/:teacherId", async (req, res) => {
    try {
      const teacherId = parseInt(req.params.teacherId);
      const assessments = await storage.getAssignedAssessments(teacherId);
      res.json(assessments);
    } catch (error) {
      res.status(500).json({ message: "Failed to fetch teacher assessments" });
    }
  });

  const httpServer = createServer(app);
  return httpServer;
}
