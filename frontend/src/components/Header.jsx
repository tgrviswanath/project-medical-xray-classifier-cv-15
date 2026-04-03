import React from "react";
import { AppBar, Toolbar, Typography } from "@mui/material";
import MedicalServicesIcon from "@mui/icons-material/MedicalServices";

export default function Header() {
  return (
    <AppBar position="static" sx={{ bgcolor: "#1a237e" }}>
      <Toolbar>
        <MedicalServicesIcon sx={{ mr: 1 }} />
        <Typography variant="h6" fontWeight="bold">Medical X-Ray Classifier</Typography>
      </Toolbar>
    </AppBar>
  );
}
