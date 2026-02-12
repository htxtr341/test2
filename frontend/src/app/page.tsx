"use client";

import { useEffect } from "react";
import { configureAmplify } from "@/lib/amplify-config";
import AuthProvider from "@/components/AuthProvider";
import ChatWindow from "@/components/ChatWindow";

export default function Home() {
  useEffect(() => {
    configureAmplify();
  }, []);

  return (
    <AuthProvider>
      <ChatWindow />
    </AuthProvider>
  );
}
