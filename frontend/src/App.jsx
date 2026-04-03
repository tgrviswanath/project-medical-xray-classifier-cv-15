import React from "react";
import { Container } from "@mui/material";
import Header from "./components/Header";
import ClassifyPage from "./pages/ClassifyPage";

export default function App() {
  return (
    <>
      <Header />
      <Container maxWidth="lg" sx={{ py: 4 }}>
        <ClassifyPage />
      </Container>
    </>
  );
}
