import React, { useState, useRef, useCallback } from "react";
import {
  Box, Button, CircularProgress, Grid, Paper, Stack,
  Typography, Alert, LinearProgress, Chip,
} from "@mui/material";
import CloudUploadIcon from "@mui/icons-material/CloudUpload";
import BiotechIcon from "@mui/icons-material/Biotech";
import { classifyXray } from "../services/xrayApi";

export default function ClassifyPage() {
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef(null);
  const fileRef = useRef(null);

  const handleFile = useCallback((file) => {
    if (!file) return;
    setError(null); setResult(null);
    fileRef.current = file;
    setPreview(URL.createObjectURL(file));
  }, []);

  const handleDrop = (e) => { e.preventDefault(); setDragging(false); handleFile(e.dataTransfer.files?.[0]); };

  const handleClassify = async () => {
    if (!fileRef.current) return;
    setLoading(true); setError(null);
    try {
      const fd = new FormData();
      fd.append("file", fileRef.current);
      const { data } = await classifyXray(fd);
      setResult(data);
    } catch (err) {
      setError(err.response?.data?.detail || "Classification failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Grid container spacing={3}>
      <Grid item xs={12} md={5}>
        <Paper elevation={3} sx={{ p: 3 }}>
          <Typography variant="h6" fontWeight={600} gutterBottom>Upload X-Ray Image</Typography>
          <Box
            onDrop={handleDrop} onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)} onClick={() => inputRef.current?.click()}
            sx={{
              border: "2px dashed", borderColor: dragging ? "primary.main" : "grey.400",
              borderRadius: 2, p: 4, textAlign: "center", cursor: "pointer",
              bgcolor: "grey.50", minHeight: 160,
              display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center",
            }}
          >
            <CloudUploadIcon sx={{ fontSize: 48, color: "primary.main", mb: 1 }} />
            <Typography variant="body1" fontWeight={500}>Drag & drop or click to upload</Typography>
            <Typography variant="caption" color="text.disabled" mt={1}>JPG, PNG, BMP, WebP</Typography>
          </Box>
          <input ref={inputRef} type="file" accept="image/*" style={{ display: "none" }} onChange={(e) => handleFile(e.target.files?.[0])} />
          {preview && (
            <Box mt={2} textAlign="center">
              <img src={preview} alt="preview" style={{ maxWidth: "100%", maxHeight: 220, borderRadius: 8, filter: "grayscale(80%)", border: "1px solid #e0e0e0" }} />
            </Box>
          )}
          {error && <Alert severity="error" sx={{ mt: 2 }}>{error}</Alert>}
          <Stack direction="row" spacing={1.5} mt={2}>
            <Button variant="contained" fullWidth onClick={handleClassify} disabled={!preview || loading}
              startIcon={loading ? <CircularProgress size={18} color="inherit" /> : <BiotechIcon />}>
              {loading ? "Classifying…" : "Classify X-Ray"}
            </Button>
            <Button variant="outlined" onClick={() => { setPreview(null); setResult(null); fileRef.current = null; }} disabled={loading}>Reset</Button>
          </Stack>
        </Paper>
      </Grid>
      <Grid item xs={12} md={7}>
        <Paper elevation={3} sx={{ p: 3, minHeight: 300 }}>
          <Typography variant="h6" fontWeight={600} gutterBottom>Classification Results</Typography>
          {!result && !loading && (
            <Box display="flex" alignItems="center" justifyContent="center" minHeight={240} color="text.disabled">
              <Typography variant="body2">Upload an X-ray and click "Classify X-Ray".</Typography>
            </Box>
          )}
          {loading && (
            <Box display="flex" alignItems="center" justifyContent="center" minHeight={240}>
              <Stack alignItems="center" spacing={2}>
                <CircularProgress size={48} />
                <Typography variant="body2" color="text.secondary">Analyzing X-ray…</Typography>
              </Stack>
            </Box>
          )}
          {result && !loading && (
            <Stack spacing={2}>
              <Stack direction="row" spacing={1} flexWrap="wrap">
                <Chip label={`Finding: ${result.finding}`} color={result.finding === "Normal" ? "success" : "error"} sx={{ fontWeight: 700 }} />
                <Chip label={`${result.top_condition} (${result.confidence}%)`} variant="outlined" />
              </Stack>
              <Typography variant="subtitle2" color="text.secondary">Condition Probabilities</Typography>
              {Object.entries(result.condition_scores || {}).map(([cond, score]) => (
                <Box key={cond}>
                  <Stack direction="row" justifyContent="space-between">
                    <Typography variant="body2">{cond}</Typography>
                    <Typography variant="body2" fontWeight={600}>{score}%</Typography>
                  </Stack>
                  <LinearProgress variant="determinate" value={score} sx={{ height: 8, borderRadius: 4, mt: 0.5 }} />
                </Box>
              ))}
              <Typography variant="caption" color="text.disabled">
                ⚠ For research/demo purposes only. Not for clinical use.
              </Typography>
            </Stack>
          )}
        </Paper>
      </Grid>
    </Grid>
  );
}
