package com.pires.RegistroDeGastos.Controller;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping; // modifica: devolver status HTTP junto com a mensagem
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.pires.RegistroDeGastos.Service.UserService;

@RestController
@RequestMapping("/api/auth")
public class AuthController {

    private final UserService service;

    public AuthController(UserService service) {
        this.service = service;
    }

    @PostMapping("/login")
    public ResponseEntity<String> login(@RequestBody LoginRequest req) { 
        if (service.login(req.email(), req.senha())) { // modifica: confere e-mail e senha no banco
            return ResponseEntity.ok("ok");
        }
        return ResponseEntity.status(401).body("E-mail ou senha inválidos"); 
    }

    public record LoginRequest(String email, String senha) {}
}
