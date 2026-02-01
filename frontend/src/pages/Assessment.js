import React, { useEffect, useState, useRef } from "react";
import { Box, Typography, Button, Divider, TextField, Paper, CircularProgress, LinearProgress } from "@mui/material";
import { useNavigate, useLocation } from "react-router-dom";
import { startAssessment, startAssessmentWithProgress, runCodeLegacy, runCustom, runCodeForAssessment, runCustomForAssessment, submitLevel, completeAssessment } from "../services/api";
import { getUserProgress, updateUserProgress, refreshUserProgress } from "../utils/userProgress";
import { syncUser, postAssessment } from "../services/adminApi";
import { LEVEL_ORDER } from "../utils/levelUtils";
import { applyPass, applyFail, isProgressLocked, formatLockDate } from "../utils/progressionRules";

export default function Assessment() {
  const navigate = useNavigate();
  const location = useLocation();
  const level = (location.state && location.state.level) || "Beginner";

  // Guard: prevent taking completed/locked levels
  useEffect(() => {
    // Refresh progress from server to avoid stale localStorage data
    const checkAccess = async () => {
      let progress;
      try {
        progress = await refreshUserProgress();
      } catch (e) {
        progress = getUserProgress(); // Fallback to local
      }

      // Lock guard (Not Graduated cooldown)
      if (isProgressLocked(progress)) {
        // Redirect to levels with a quick alert for clarity
        alert(`Assessment locked. You can restart from Beginner on ${formatLockDate(progress)}.`);
        navigate("/levels", { replace: true });
        return;
      }

      // Use currentLevel from server (accounts for demotion)
      const currentLevel = progress.currentLevel || "Beginner";

      // If user is already graduated, block access
      if (progress.graduated) {
        navigate("/levels", { replace: true });
        return;
      }

      // NOTE: Don't check status === "COMPLETED" - after demotion, old PASSED assessments still exist
      // The server's currentLevel is the source of truth

      // If the requested level doesn't match current level, redirect to correct level
      if (level !== currentLevel) {
        navigate("/assessment", {
          replace: true,
          state: { level: currentLevel, refresh: Date.now() }
        });
      }
    };
    
    checkAccess();
  }, [level, navigate]);

  const generateStarter = (q) => {
    if (!q) return "";
    // Handle both camelCase and snake_case
    const fn = q.function || q.function_name || "solve";
    const vis = Array.isArray(q.visibleTestCases) ? q.visibleTestCases : [];
    const first = vis[0] || { input: [] };
    
    // Determine function arguments based on input type
    // Key insight: If the input IS a list/object, it's a SINGLE argument
    // Only multiple arguments if input is an array of primitives meant as separate args
    let argNames = [];
    let exampleCallArgs = "";
    
    const input = first.input;
    
    if (input === undefined || input === null) {
      // No input - no args
      argNames = [];
      exampleCallArgs = "";
    } else if (Array.isArray(input)) {
      // Check if this array represents a LIST as a single argument
      // vs multiple separate arguments
      // Heuristic: If sample_input starts with '[', treat as single list arg
      const sampleInput = q.sample_input || "";
      const looksLikeListArg = typeof sampleInput === 'string' && sampleInput.trim().startsWith('[');
      
      if (looksLikeListArg) {
        // Single list argument
        argNames = ["nums"];
        exampleCallArgs = JSON.stringify(input);
      } else {
        // Multiple separate arguments
        argNames = input.map((_, idx) => `arg${idx + 1}`);
        exampleCallArgs = input.map(v => {
          try { return JSON.stringify(v); } catch { return String(v); }
        }).join(", ");
      }
    } else if (typeof input === 'object') {
      // Object input - single argument
      argNames = ["data"];
      try { exampleCallArgs = JSON.stringify(input); } catch { exampleCallArgs = String(input); }
    } else {
      // Single primitive value
      argNames = ["n"];
      try { exampleCallArgs = JSON.stringify(input); } catch { exampleCallArgs = String(input); }
    }

    const signature = `def ${fn}(${argNames.join(", ")}):`;
    const body = "    # TODO: write your logic here (return or print the result)\n    pass";
    const example = exampleCallArgs
      ? `\n# Example:\n# print(${fn}(${exampleCallArgs}))`
      : "";

    return `${signature}\n${body}${example}\n`;
  };

  const TOTAL_QUESTIONS = 5;
  
  // Level-specific assessment durations (in minutes)
  // Based on expected solve times per question complexity
  const LEVEL_DURATIONS = {
    "Beginner": 30,       // 5 questions × ~6 mins each
    "Intermediate1": 45,  // 5 questions × ~9 mins each
    "Intermediate2": 60,  // 5 questions × ~12 mins each
    "Specialist1": 75,    // 5 questions × ~15 mins each
    "Specialist2": 90,    // 5 questions × ~18 mins each
  };
  
  const getDurationForLevel = (lvl) => {
    return (LEVEL_DURATIONS[lvl] || 45) * 60; // Convert to seconds, default 45 mins
  };
  
  const TOTAL_TIME_SECONDS = getDurationForLevel(level);

  // Assessment state
  const [assessmentId, setAssessmentId] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [question, setQuestion] = useState(null);
  const [questionIndex, setQuestionIndex] = useState(0);
  const [code, setCode] = useState("");
  const [codes, setCodes] = useState({});
  const [output, setOutput] = useState("");
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);  // For AI question generation
  const [timeLeft, setTimeLeft] = useState(TOTAL_TIME_SECONDS);
  const [customInput, setCustomInput] = useState("");
  const [showResult, setShowResult] = useState(false);
  const [resultSummary, setResultSummary] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [generationInfo, setGenerationInfo] = useState(null);  // AI generation metadata
  
  // Progress tracking state
  const [progressLogs, setProgressLogs] = useState([]);
  const [progressPercent, setProgressPercent] = useState(0);
  const [currentStep, setCurrentStep] = useState("");

  const tabSwitchCount = useRef(0);
  const assessmentStarted = useRef(false);  // Prevent double-start
  const logsEndRef = useRef(null);  // For auto-scrolling logs

  const goToAssessmentLevel = (targetLevel) => {
    setShowResult(false);
    setQuestionIndex(0);
    setTimeLeft(TOTAL_TIME_SECONDS);
    navigate("/assessment", {
      state: { level: targetLevel, refresh: Date.now() }
    });
  };

  /* ================= START ASSESSMENT & LOAD QUESTIONS ================= */
  useEffect(() => {
    let cancelled = false;
    
    // Helper to add a log entry
    const addLog = (type, message, data = {}) => {
      const timestamp = new Date().toLocaleTimeString();
      const icon = {
        'STEP': '📍',
        'TOOL_CALL': '🔧',
        'QUESTION_GENERATED': '📝',
        'VERIFICATION': data.passed ? '✅' : '❌',
        'COMPLETE': '🎉',
        'ERROR': '❌',
        'SESSION_START': '🚀',
      }[type] || '•';
      
      setProgressLogs(prev => [...prev, { timestamp, type, message, icon, data }]);
    };
    
    // Start assessment - try pool first, fall back to generation if needed
    (async () => {
      // Prevent double-start
      if (assessmentStarted.current) return;
      assessmentStarted.current = true;
      
      setGenerating(true);
      setLoadError("");
      setProgressLogs([]);
      setProgressPercent(0);
      
      try {
        // FIRST: Try to start from pre-generated pool (instant!)
        addLog('SESSION_START', `Loading questions for ${level}...`);
        const poolResult = await startAssessment("python", level, false);
        
        // Check if we got questions from pool OR fallback (both are instant, no generation needed)
        if (poolResult.success && poolResult.questions && poolResult.questions.length > 0) {
          // Questions loaded instantly (from pool or fallback)!
          const source = poolResult.source || "unknown";
          addLog('COMPLETE', `Loaded ${poolResult.questions.length} questions from ${source}!`);
          setProgressPercent(100);
          
          setAssessmentId(poolResult.assessment?.id);
          setQuestions(poolResult.questions || []);
          setGenerationInfo({ source, ...poolResult.generationMetadata });
          
          // Load first question
          if (poolResult.questions.length > 0) {
            const q = poolResult.questions[0];
            const starter = generateStarter(q);
            setQuestion(q);
            setCode(starter);
            setCodes({ 0: starter });
            setOutput("");
            
            const first = (q.visibleTestCases && q.visibleTestCases[0]) || { input: [] };
            const defaultInput = Array.isArray(first.input) ? first.input : [first.input];
            try {
              setCustomInput(JSON.stringify(defaultInput));
            } catch {
              setCustomInput("");
            }
          }
          
          setGenerating(false);
          return; // Done! No need for streaming generation
        }
        
        // FALLBACK: No questions returned, use streaming generation
        console.log("Pool/fallback returned no questions, falling back to streaming generation");
        addLog('SESSION_START', `Generating fresh questions for ${level}...`);
        setProgressPercent(0);
        
        // Use streaming API for real-time progress updates
        await startAssessmentWithProgress(
          "python",
          level,
          // onProgress callback
          (event) => {
            if (cancelled) return;
            
            const { type, data } = event;
            
            switch (type) {
              case 'STEP':
                setCurrentStep(data.message);
                if (data.progress) setProgressPercent(data.progress);
                addLog('STEP', data.message, data);
                break;
              case 'TOOL_CALL':
                addLog('TOOL_CALL', `${data.tool}: ${data.status}`, data);
                break;
              case 'QUESTION_GENERATED':
                addLog('QUESTION_GENERATED', `Question ${data.question_num}: ${data.function_name}`, data);
                break;
              case 'VERIFICATION':
                addLog('VERIFICATION', `Q${data.question_num} verification: ${data.passed ? 'PASSED' : 'FAILED'}`, data);
                break;
              default:
                if (data?.message) addLog(type, data.message, data);
            }
          },
          // onComplete callback
          (result) => {
            if (cancelled) return;
            
            setProgressPercent(100);
            addLog('COMPLETE', `Generation complete! ${result.questions?.length || 0} questions ready.`);
            
            if (!result.success) {
              setLoadError(result.error || "Failed to generate questions.");
              setGenerating(false);
              return;
            }
            
            // Store assessment info
            setAssessmentId(result.assessment?.id);
            setQuestions(result.questions || []);
            setGenerationInfo(result.metadata);
            
            // Load first question
            if (result.questions && result.questions.length > 0) {
              const q = result.questions[0];
              const starter = generateStarter(q);
              setQuestion(q);
              setCode(starter);
              setCodes({ 0: starter });
              setOutput("");
              
              const first = (q.visibleTestCases && q.visibleTestCases[0]) || { input: [] };
              const defaultInput = Array.isArray(first.input) ? first.input : [first.input];
              try {
                setCustomInput(JSON.stringify(defaultInput));
              } catch {
                setCustomInput("");
              }
            } else {
              setLoadError("No questions received. Please try again.");
            }
            
            setGenerating(false);
          },
          // onError callback
          (error) => {
            if (cancelled) return;
            addLog('ERROR', error);
            setLoadError(error || "Failed to start assessment. Check backend (port 5000) and retry.");
            setGenerating(false);
          }
        );
        
      } catch (e) {
        if (!cancelled) {
          addLog('ERROR', e.message || "Connection failed");
          setLoadError("Failed to start assessment. Check backend (port 5000) and retry.");
          setGenerating(false);
        }
      }
    })();
    
    return () => {
      cancelled = true;
    };
  }, [level]);
  
  // Auto-scroll logs to bottom
  useEffect(() => {
    if (logsEndRef.current) {
      logsEndRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [progressLogs]);
  
  /* ================= LOAD QUESTION BY INDEX ================= */
  useEffect(() => {
    // Skip if we're still generating or have no questions
    if (generating || questions.length === 0) return;
    
    // Load question from already-fetched questions array
    if (questionIndex < questions.length) {
      const q = questions[questionIndex];
      
      // Use existing code if available, otherwise generate starter
      const existingCode = codes[questionIndex];
      const starter = existingCode || generateStarter(q);
      
      setQuestion(q);
      setCode(starter);
      if (!existingCode) {
        setCodes(prev => ({ ...prev, [questionIndex]: starter }));
      }
      setOutput("");
      
      const first = (q.visibleTestCases && q.visibleTestCases[0]) || { input: [] };
      const defaultInput = Array.isArray(first.input) ? first.input : [first.input];
      try {
        setCustomInput(JSON.stringify(defaultInput));
      } catch {
        setCustomInput("");
      }
    }
  }, [questionIndex, questions, generating]);

  /* ================= TIMER ================= */
  useEffect(() => {
    const timer = setInterval(() => {
      setTimeLeft((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          alert("⏱ Time is up! Assessment finished.");
          navigate("/skills");
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, [navigate]);

  const formatTime = () => {
    const m = String(Math.floor(timeLeft / 60)).padStart(2, "0");
    const s = String(timeLeft % 60).padStart(2, "0");
    return `${m}:${s}`;
  };
  const formatDuration = (seconds) => {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return `${m} minutes${s ? ` ${s} seconds` : ""}`;
  };

  /* ================= TAB SWITCH DETECTION ================= */
  useEffect(() => {
    const handleVisibilityChange = () => {
      if (document.hidden) {
        tabSwitchCount.current += 1;

        if (tabSwitchCount.current === 1) {
          alert("⚠ Warning: Do not switch tabs again.");
        } else {
          alert("❌ Tab switched twice. Assessment ended.");
          navigate("/skills");
        }
      }
    };

    document.addEventListener("visibilitychange", handleVisibilityChange);
    return () =>
      document.removeEventListener("visibilitychange", handleVisibilityChange);
  }, [navigate]);

  /* ================= RUN CODE ================= */
  const handleRunCode = async () => {
    if (!code.trim()) {
      alert("Please write code first");
      return;
    }

    setLoading(true);
    setOutput("");

    try {
      let res;
      
      // Use assessment-specific endpoint if we have an assessment ID (pool-based)
      if (assessmentId) {
        const poolQuestionId = question?.poolQuestionId || question?.id;
        res = await runCodeForAssessment(
          assessmentId,
          questionIndex,
          codes[questionIndex] || code,
          poolQuestionId
        );
      } else {
        // Fallback to legacy endpoint
        res = await runCodeLegacy(level, codes[questionIndex] || code, questionIndex);
      }

      if (!res.success) {
        setOutput("❌ Error:\n" + res.error);
        setLoading(false);
        return;
      }

      let text = "▶ Visible Test Case Results\n\n";

      res.results.forEach((r, i) => {
        if (i === 0) {
          text += `Test Case 1\n`;
        text += `Input: ${JSON.stringify(r.input)}\n`;
        text += `Expected: ${r.expected}\n`;
        text += `Your Output: ${r.actual}\n`;
        text += r.passed ? "✅ Passed\n\n" : "❌ Failed\n\n";
        } else {
          text += `Test Case ${i + 1} : ${r.passed ? "✅ Passed" : "❌ Failed"}\n`;
        }
      });

      setOutput(text);
    } catch {
      setOutput("❌ Error running code");
    }

    setLoading(false);
  };

  /* ================= RESET CODE ================= */
  const handleResetCode = () => {
    if (question) {
      const starter = generateStarter(question);
      setCode(starter);
      setCodes(prev => ({ ...prev, [questionIndex]: starter }));
      setOutput("");
    }
  };

  /* ================= RUN CUSTOM INPUT ================= */
  const parseCustomArgs = (text) => {
    try {
      const parsed = JSON.parse(text);
      return Array.isArray(parsed) ? parsed : [parsed];
    } catch {
      return text
        .split(",")
        .map(s => s.trim())
        .filter(Boolean)
        .map((token) => {
          try {
            return JSON.parse(token);
          } catch {
            const n = Number(token);
            return Number.isNaN(n) ? token : n;
          }
        });
    }
  };

  const handleRunCustom = async () => {
    if (!code.trim()) {
      alert("Please write code first");
      return;
    }
    const args = parseCustomArgs(customInput || "[]");
    setLoading(true);
    try {
      let res;
      
      // Use assessment-specific endpoint if we have an assessment ID (pool-based)
      if (assessmentId) {
        const poolQuestionId = question?.poolQuestionId || question?.id;
        res = await runCustomForAssessment(
          assessmentId,
          questionIndex,
          codes[questionIndex] || code,
          args,
          poolQuestionId
        );
      } else {
        // Fallback to legacy endpoint
        res = await runCustom(level, codes[questionIndex] || code, args, questionIndex);
      }
      
      if (!res.success) {
        setOutput("❌ Error:\n" + (res.error || "Custom run failed"));
      } else {
        setOutput(`▶ Custom Run\n\nYour Output: ${res.output}`);
      }
    } catch {
      setOutput("❌ Error running custom input");
    }
    setLoading(false);
  };

  /* ================= PREVIOUS ================= */
  const handlePrevious = () => {
    if (questionIndex > 0) {
      setQuestionIndex((prev) => prev - 1);
    }
  };

  /* ================= NEXT ================= */
  const handleNext = () => {
    if (questionIndex !== TOTAL_QUESTIONS - 1) {
      setQuestionIndex((prev) => prev + 1);
      return;
    }

    // Final submission for the level
    (async () => {
      if (!code.trim()) {
        alert("Please write code before submitting");
        return;
      }
      setLoading(true);
      try {
        // Build answers with pool question IDs
        const answers = Array.from({ length: TOTAL_QUESTIONS }).map((_, idx) => {
          const q = questions[idx];
          return {
            questionIndex: idx,
            code: codes[idx] || "",
            poolQuestionId: q?.poolQuestionId || q?.id
          };
        });
        
        // Use pool-based complete endpoint if we have an assessment ID
        let res;
        if (assessmentId) {
          res = await completeAssessment(assessmentId, answers);
        } else {
          // Fallback to legacy endpoint
          res = await submitLevel(level, answers.map(a => ({ index: a.questionIndex, code: a.code })));
        }
        
        if (!res.success) {
          alert(res.error || "Submission failed");
          setLoading(false);
          return;
        }

        // Handle response - pool-based returns result object
        const result = res.result || res;
        const score = result.score || res.score;
        const passed = result.passed || res.passed;
        const progress = getUserProgress();

        if (!progress.levels[level]) {
          progress.levels[level] = { score: 0, status: "NOT_STARTED" };
        }
        // update score
        progress.levels[level].score = score;

        // apply rules (pass/demote/lock)
        if (passed) {
          applyPass(progress, level);
        } else {
          applyFail(progress, level);
        }
        const nextLevel = progress.graduated ? "COMPLETED" : (progress.currentLevel || "Beginner");

        updateUserProgress(progress);
        
        // Also update the user object in localStorage to keep it in sync
        try {
          const storedUser = JSON.parse(localStorage.getItem("user") || "{}");
          storedUser.current_level = progress.currentLevel;
          storedUser.currentLevel = progress.currentLevel;
          storedUser.graduated = progress.graduated;
          storedUser.beginner_attempts_left = progress.beginnerAttemptsLeft;
          storedUser.locked_until = progress.lockUntil;
          storedUser.is_on_retry = progress.isOnRetry;  // Sync retry state!
          storedUser.isOnRetry = progress.isOnRetry;
          localStorage.setItem("user", JSON.stringify(storedUser));
        } catch (e) {
          console.warn("Failed to update user in localStorage:", e);
        }

        const timeTaken = TOTAL_TIME_SECONDS - timeLeft;
        // Show result overlay with score
        setResultSummary({
          level,
          score,
          passed,
          graduated: !!progress.graduated,
          nextLevel,
          timeTakenSeconds: timeTaken,
          totalQuestions: res.totalQuestions ?? res.totalTestCases ?? TOTAL_QUESTIONS,
          correctQuestions: res.correctQuestions ?? 0,
          partialQuestions: res.partialQuestions ?? 0,
          wrongQuestions: res.wrongQuestions ?? 0,
        });
        setShowResult(true);

        // Write to admin candidate history (local)
        const history = JSON.parse(localStorage.getItem("candidate_history") || "[]");
        const userInfo = JSON.parse(localStorage.getItem("user") || "{}");
        const toReportLabel = (lvl) => {
          switch (lvl) {
            case "Intermediate1": return "Intermediate 1";
            case "Intermediate2": return "Intermediate 2";
            case "Specialist1": return "Specialist 1";
            case "Specialist2": return "Specialist 2";
            default: return "Beginner";
          }
        };
        history.push({
          userId: userInfo.email || "unknown",
          name: userInfo.name || "User",
          email: userInfo.email || "",
          level: toReportLabel(level),
          scorePercent: score,
          total: res.totalTestCases,
          passed,
          duration: timeTaken,
          timestamp: Date.now(),
          questions: (res.perQuestion || []).map((q, idx) => ({
            question: `Question ${idx + 1}`,
            yourAnswer: q.passed ? "Correct" : "Wrong",
            expectedAnswer: q.passed ? "—" : "—",
            passed: q.passed
          }))
        });
        localStorage.setItem("candidate_history", JSON.stringify(history));

        // --------- DB SYNC (best-effort) ----------
        try {
          await syncUser(userInfo.name || "User", userInfo.email || "");
          await postAssessment({
            user_email: userInfo.email || "",
            name: userInfo.name || "User",
            skill: "Python",
            level,
            next_level: nextLevel,
            score_percent: score,
            total_tests: res.totalTestCases,
            passed,
            duration_sec: timeTaken,
            questions: (res.perQuestion || []).map((q, idx) => ({
              question_idx: idx,
              expected: "—",
              actual: q.passed ? "Correct" : "Wrong",
              passed: q.passed,
            })),
          });
        } catch (e) {
          // Non-blocking: keep local history if network fails
          console.warn("DB sync failed", e);
        }

        // Auto-navigate to Levels after showing score briefly
        setLoading(false);
        setTimeout(() => {
          navigate("/levels");
        }, 3000);
        return;
      } catch {
        alert("Submission error");
      }
      setLoading(false);
    })();
  };

  /* ================= LOADING/ERROR ================= */
  if (loadError) {
    return (
      <Box sx={{ p: 4 }}>
        <Typography sx={{ mb: 2 }}>{loadError}</Typography>
        <Button
          variant="contained"
          sx={{ mr: 2 }}
          onClick={() => {
            setLoadError("");
            assessmentStarted.current = false;
            setQuestion(null);
            setQuestions([]);
          }}
        >
          Retry
        </Button>
        <Button variant="outlined" onClick={() => navigate("/levels")}>
          Back to Levels
        </Button>
      </Box>
    );
  }

  if (generating) {
    return (
      <Box sx={{ 
        p: 4, 
        display: "flex", 
        flexDirection: "column", 
        alignItems: "center",
        minHeight: "100vh",
        bgcolor: "#0f172a"
      }}>
        {/* Header */}
        <Box sx={{ textAlign: "center", mb: 4, mt: 2 }}>
          <Typography variant="h4" sx={{ mb: 1, fontWeight: 700, color: "#fff" }}>
            🧠 AI Question Generator
          </Typography>
          <Typography sx={{ color: "#94a3b8" }}>
            Creating unique {level} questions just for you
          </Typography>
        </Box>
        
        {/* Progress Bar */}
        <Box sx={{ width: "100%", maxWidth: 600, mb: 3 }}>
          <Box sx={{ display: "flex", justifyContent: "space-between", mb: 1 }}>
            <Typography sx={{ color: "#64748b", fontSize: 14 }}>
              {currentStep || "Initializing..."}
            </Typography>
            <Typography sx={{ color: "#64748b", fontSize: 14 }}>
              {progressPercent}%
            </Typography>
          </Box>
          <LinearProgress 
            variant="determinate" 
            value={progressPercent} 
            sx={{ 
              height: 8, 
              borderRadius: 4,
              bgcolor: "#1e293b",
              "& .MuiLinearProgress-bar": {
                bgcolor: "#22c55e",
                borderRadius: 4,
              }
            }} 
          />
        </Box>
        
        {/* Live Logs */}
        <Box sx={{ 
          width: "100%", 
          maxWidth: 700, 
          flex: 1,
          display: "flex",
          flexDirection: "column",
        }}>
          <Typography sx={{ color: "#94a3b8", mb: 1, fontSize: 14, fontWeight: 600 }}>
            📋 Live Generation Logs
          </Typography>
          <Paper sx={{ 
            flex: 1,
            p: 2,
            bgcolor: "#1e293b",
            borderRadius: 2,
            border: "1px solid #334155",
            minHeight: 350,
            maxHeight: 450,
            overflow: "auto",
            fontFamily: "monospace",
          }}>
            {progressLogs.length === 0 ? (
              <Typography sx={{ color: "#64748b", fontStyle: "italic" }}>
                Waiting for events...
              </Typography>
            ) : (
              progressLogs.map((log, idx) => (
                <Box 
                  key={idx} 
                  sx={{ 
                    display: "flex", 
                    gap: 1, 
                    mb: 0.5,
                    py: 0.5,
                    borderBottom: "1px solid #334155",
                    "&:last-child": { borderBottom: "none" }
                  }}
                >
                  <Typography sx={{ 
                    color: "#64748b", 
                    fontSize: 12, 
                    minWidth: 70,
                    fontFamily: "monospace"
                  }}>
                    {log.timestamp}
                  </Typography>
                  <Typography sx={{ fontSize: 14 }}>
                    {log.icon}
                  </Typography>
                  <Typography sx={{ 
                    color: log.type === 'ERROR' ? '#ef4444' : 
                           log.type === 'COMPLETE' ? '#22c55e' : 
                           log.type === 'VERIFICATION' && log.data?.passed ? '#22c55e' :
                           log.type === 'VERIFICATION' ? '#f59e0b' : '#e2e8f0',
                    fontSize: 13,
                    fontFamily: "monospace"
                  }}>
                    {log.message}
                  </Typography>
                </Box>
              ))
            )}
            <div ref={logsEndRef} />
          </Paper>
        </Box>
        
        {/* Info */}
        <Box sx={{ mt: 3, textAlign: "center" }}>
          <Typography sx={{ color: "#64748b", fontSize: 13 }}>
            ⏱ This typically takes 30-60 seconds • Logs are saved to server
          </Typography>
        </Box>
      </Box>
    );
  }

  if (!question) {
    return (
      <Box sx={{ p: 4, display: "flex", alignItems: "center", gap: 2 }}>
        <CircularProgress size={24} />
        <Typography>Loading assessment...</Typography>
      </Box>
    );
  }

  /* ================= UI ================= */
  return (
    <Box sx={{ minHeight: "100vh", background: "#F8FAFC" }}>
      {/* HEADER */}
      <Box
        sx={{
          height: 64,
          px: 3,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          borderBottom: "1px solid #E5E7EB",
          background: "#fff",
        }}
      >
        <Button onClick={() => navigate("/skills")}>← Exit</Button>

        <Typography fontWeight={600}>
          {level} · Question {questionIndex + 1}/{TOTAL_QUESTIONS}
        </Typography>

        <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
          <Typography variant="caption" color="text.secondary">
            {LEVEL_DURATIONS[level] || 45} min limit
          </Typography>
          <Box
            sx={{
              px: 2,
              py: 0.5,
              borderRadius: 20,
              background: timeLeft < 300 ? "#DC2626" : timeLeft < 600 ? "#F59E0B" : "#16A34A",
              color: "#fff",
              fontSize: 14,
              fontWeight: 600,
            }}
          >
            ⏱ {formatTime()}
          </Box>
        </Box>
      </Box>

      {/* CONTENT */}
      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: "40% 60%",
          height: "calc(100vh - 64px)",
        }}
      >
        {/* LEFT */}
        <Box sx={{ p: 3, background: "#fff" }}>
          <Typography fontWeight={700} mb={2}>
            Problem Statement
          </Typography>

          <Typography fontWeight={600}>{question.questionText || question.question_text || "No question text available"}</Typography>

          <Divider sx={{ my: 2 }} />

          <Typography fontWeight={600}>Visible Test Cases</Typography>
          {(question.visibleTestCases || []).length > 0 ? (
            (question.visibleTestCases || []).map((tc, i) => (
              <Typography key={i} fontSize={14} mt={1}>
                Input: {JSON.stringify(tc.input)} → Output: {tc.output}
              </Typography>
            ))
          ) : (
            <Typography fontSize={14} mt={1} color="text.secondary">
              Sample: {question.sample_input || "N/A"} → {question.sample_output || "N/A"}
            </Typography>
          )}
        </Box>

        {/* RIGHT */}
        <Box
          sx={{
            p: 3,
            background: "#020617",
            color: "#E5E7EB",
            display: "flex",
            flexDirection: "column",
          }}
        >
          <Typography fontWeight={600} mb={1}>
            Code Editor
          </Typography>

          <textarea
            value={code}
            onChange={(e) => {
              const val = e.target.value;
              setCode(val);
              setCodes(prev => ({ ...prev, [questionIndex]: val }));
            }}
            placeholder={`def ${question.function}(n):\n    pass`}
            style={{
              flex: 1,
              background: "#020617",
              color: "#E5E7EB",
              border: "1px solid #334155",
              borderRadius: 6,
              padding: 12,
              fontFamily: "monospace",
              fontSize: 14,
              resize: "none",
            }}
          />

          <Box sx={{ display: "flex", gap: 2, mt: 2 }}>
            <Button
              variant="outlined"
              color="inherit"
              onClick={handleRunCode}
              disabled={loading}
            >
              RUN CODE
            </Button>

            <Button
              variant="outlined"
              color="warning"
              onClick={handleResetCode}
              disabled={loading}
            >
              RESET CODE
            </Button>

            <Button
              variant="outlined"
              onClick={handlePrevious}
              disabled={questionIndex === 0 || loading}
            >
              ← PREVIOUS
            </Button>

            <Button variant="contained" onClick={handleNext}>
              {questionIndex === TOTAL_QUESTIONS - 1 ? "SUBMIT" : "NEXT →"}
            </Button>
          </Box>

          {/* Custom Input Runner */}
          <Box sx={{ display: "flex", alignItems: "center", gap: 2, mt: 2 }}>
            <TextField
              fullWidth
              size="small"
              label="Custom Input (JSON or comma-separated)"
              value={customInput}
              onChange={(e) => setCustomInput(e.target.value)}
              sx={{
                input: { color: "#E5E7EB" },
                label: { color: "#9CA3AF" },
                "& .MuiOutlinedInput-root": {
                  "& fieldset": { borderColor: "#334155" },
                  "&:hover fieldset": { borderColor: "#64748B" },
                },
              }}
            />
            <Button variant="outlined" onClick={handleRunCustom} disabled={loading}>
              TEST CUSTOM INPUT
            </Button>
          </Box>

          <Box
            sx={{
              mt: 2,
              p: 2,
              border: "1px solid #334155",
              borderRadius: 6,
              minHeight: 120,
              whiteSpace: "pre-wrap",
              fontFamily: "monospace",
              fontSize: 13,
            }}
          >
            {output || "Output will appear here"}
          </Box>
        </Box>
      </Box>

      {/* RESULT OVERLAY */}
      {showResult && resultSummary && (
        <Box
          sx={{
            position: "fixed",
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            background: "rgba(0,0,0,0.5)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 1000
          }}
        >
          <Paper
            elevation={0}
            sx={{
              width: 620,
              maxWidth: "90vw",
              p: 3,
              borderRadius: 2,
              background: "#fff",
              border: "1px solid #e5e7eb"
            }}
          >
            <Paper
              elevation={0}
              sx={{
                p: 2.5,
                border: "1px solid #e5e7eb",
                borderRadius: 2,
                textAlign: "center",
                mb: 2
              }}
            >
              <Typography variant="h6" sx={{ fontWeight: 700 }}>
                🎉 Test Completed!
              </Typography>
              <Typography sx={{ mt: 1, fontWeight: 600 }}>
                Your Final Score is: {Math.round(resultSummary.score)}%
              </Typography>
            </Paper>

            <Paper
              elevation={0}
              sx={{
                p: 2.5,
                border: "1px solid #e5e7eb",
                borderRadius: 2,
                mb: 2
              }}
            >
              <Typography sx={{ fontWeight: 700, mb: 1.5 }}>
                Performance Summary
              </Typography>
              <Typography>Total Questions: {resultSummary.totalQuestions}</Typography>
              <Typography>Correct Answers: {resultSummary.correctQuestions}</Typography>
              <Typography>Partially Correct: {resultSummary.partialQuestions}</Typography>
              <Typography>Wrong Answers: {resultSummary.wrongQuestions}</Typography>
              <Typography>
                Time Taken: {formatDuration(resultSummary.timeTakenSeconds)}
              </Typography>
            </Paper>

            <Paper
              elevation={0}
              sx={{
                p: 2.5,
                border: "1px solid #e5e7eb",
                borderRadius: 2,
                mb: 2
              }}
            >
              <Typography sx={{ fontWeight: 700, mb: 1 }}>
                Your Feedback
              </Typography>
              <Typography sx={{ fontSize: 14 }}>• Focus on writing clean, readable code</Typography>
              <Typography sx={{ fontSize: 14 }}>• Validate edge cases against examples</Typography>
              <Typography sx={{ fontSize: 14 }}>• Practice timed runs to improve consistency</Typography>
            </Paper>

            <Box sx={{ textAlign: "center" }}>
              {resultSummary.passed ? (
                resultSummary.graduated ? (
                  <Button
                    variant="contained"
                    onClick={() => navigate("/certificate")}
                  >
                    View Certificate
                  </Button>
                ) : (
                  <Button
                    variant="contained"
                    onClick={() => navigate("/levels")}
                  >
                    View Levels
                  </Button>
                )
              ) : (
                <Button
                  variant="contained"
                  onClick={() => goToAssessmentLevel(resultSummary.nextLevel)}
                >
                  Retry Assessment
                </Button>
              )}
            </Box>
          </Paper>
        </Box>
      )}
    </Box>
  );
}
