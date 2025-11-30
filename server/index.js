/** @format */

import express from "express";
import cors from "cors";
import { config } from "dotenv";
import morgan from "morgan";
import router from "./routes/index.js";
import { connectToDatabase } from "./db/connection.js";
import cookieParser from "cookie-parser";
config();
const app = express();

//middleware
const CORS_ORIGIN = process.env.CORS_ORIGIN || "http://localhost:3000";
app.use(cors({ origin: CORS_ORIGIN, credentials: true }));
app.use(express.json());
//Cookie Parser used to send cookies from server to client to be used in authentication
app.use(cookieParser(process.env.COOKIE_SECRET));

//used only in development mode
app.use(morgan("dev"));

// Middleware to ensure database connection before handling requests (for serverless)
app.use(async (req, res, next) => {
	try {
		// Ensure database is connected before processing request
		await connectToDatabase();
		next();
	} catch (error) {
		console.error("Database connection error in middleware:", error);
		res.status(500).json({
			message: "Database connection failed",
			error: error.message,
		});
	}
});

app.get("/", (req, res) => {
	res.send("Hello World");
});

app.use("/api", router);

//database connection
const PORT = process.env.PORT || 8000; // Changed default to 8000 to match frontend

// Only start server if not in Vercel (Vercel handles serverless)
if (process.env.VERCEL !== "1") {
	connectToDatabase()
		.then(() => {
			//connections
			app.listen(PORT, () => console.log(`Server running on port ${PORT}`));
		})
		.catch((error) => console.error("Error connecting to database: ", error));
}

// Export for Vercel serverless
export default app;
