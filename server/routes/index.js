/** @format */

import { Router } from "express";
import userRouter from "./userRoute.js";
import chatRouter from "./chatRoute.js";
import http from "http";
import https from "https";

const router = Router();

// Test route to verify routing is working
router.get("/detect", (req, res) => {
	res.json({ message: "GET route works! Use POST for actual requests." });
});

// Proxy route for Flask server /detect endpoint
router.post("/detect", (req, res) => {
	console.log("=== POST /api/detect called ===");
	console.log("Request body:", req.body);
	try {
		const postData = JSON.stringify(req.body);
		
		// Use environment variable for Flask server URL (production) or localhost (development)
		const FLASK_SERVER_URL = process.env.FLASK_SERVER_URL || "http://localhost:5000";
		const url = new URL(FLASK_SERVER_URL);
		
		const options = {
			hostname: url.hostname,
			port: url.port || (url.protocol === 'https:' ? 443 : 80),
			path: "/detect",
			method: "POST",
			headers: {
				"Content-Type": "application/json",
				"Content-Length": Buffer.byteLength(postData),
			},
		};
		
		// Use https for production (Render uses HTTPS)
		const httpModule = url.protocol === 'https:' ? https : http;
		
		const flaskRequest = httpModule.request(options, (flaskResponse) => {
			let data = "";

			flaskResponse.on("data", (chunk) => {
				data += chunk;
			});

			flaskResponse.on("end", () => {
				if (flaskResponse.statusCode === 200) {
					try {
						const jsonData = JSON.parse(data);
						res.json(jsonData);
					} catch (parseError) {
						console.error("Error parsing Flask response:", parseError);
						res.status(500).json({
							error: "Invalid response from AI model",
							message: parseError.message,
						});
					}
				} else if (flaskResponse.statusCode === 404) {
					console.error(`Flask server returned 404 - Route not found`);
					console.error(`Response: ${data}`);
					console.error(`Make sure Flask server (main.py) is running on port 5000`);
					res.status(500).json({
						error: "Flask server route not found",
						message: "The /detect endpoint is not available on Flask server",
						hint: "Make sure Flask server is running: cd server && python main.py",
						details: data,
					});
				} else {
					console.error(`Flask server error: ${flaskResponse.statusCode} - ${data}`);
					res.status(flaskResponse.statusCode || 500).json({
						error: "AI model server error",
						message: data || "Unknown error",
					});
				}
			});
		});

		flaskRequest.on("error", (error) => {
			console.error("Error connecting to Flask server:", error.message);
			console.error("This usually means Flask server is NOT running on port 5000");
			console.error("To start Flask: cd server && python main.py");
			res.status(500).json({
				error: "Failed to connect to AI model server",
				message: error.message,
				hint: "Flask server is not running. Start it with: cd server && python main.py",
			});
		});

		flaskRequest.write(postData);
		flaskRequest.end();
	} catch (error) {
		console.error("Error in proxy route:", error);
		res.status(500).json({
			error: "Internal server error",
			message: error.message,
		});
	}
});

router.use("/user", userRouter); // [domain]/api/user

router.use("/chat", chatRouter); // [domain]/api/chats

export default router;
