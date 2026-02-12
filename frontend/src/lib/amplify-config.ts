/**
 * AWS Amplify Configuration
 *
 * This file configures AWS Amplify with Cognito authentication
 * and the API Gateway endpoint for the chat backend.
 *
 * Environment variables are set from CloudFormation stack outputs.
 */

import { Amplify } from "aws-amplify";

export function configureAmplify() {
  Amplify.configure({
    Auth: {
      Cognito: {
        userPoolId: process.env.NEXT_PUBLIC_COGNITO_USER_POOL_ID || "",
        userPoolClientId:
          process.env.NEXT_PUBLIC_COGNITO_USER_POOL_CLIENT_ID || "",
        loginWith: {
          oauth: {
            domain: process.env.NEXT_PUBLIC_COGNITO_DOMAIN || "",
            scopes: ["openid", "email", "profile"],
            redirectSignIn: [
              process.env.NEXT_PUBLIC_REDIRECT_SIGN_IN ||
                "http://localhost:3000",
            ],
            redirectSignOut: [
              process.env.NEXT_PUBLIC_REDIRECT_SIGN_OUT ||
                "http://localhost:3000",
            ],
            responseType: "code",
            providers: [
              {
                custom:
                  process.env.NEXT_PUBLIC_IDP_NAME || "ExternalOIDC",
              },
            ],
          },
        },
      },
    },
  });
}

export const API_ENDPOINT =
  process.env.NEXT_PUBLIC_API_ENDPOINT || "http://localhost:8080";
