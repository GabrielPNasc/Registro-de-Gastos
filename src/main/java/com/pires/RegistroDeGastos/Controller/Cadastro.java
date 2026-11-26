package com.pires.RegistroDeGastos.Controller;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping; // modifica: devolver status HTTP junto com a mensagem
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.pires.RegistroDeGastos.Service.UserService;

@RestController
@RequestMapping("/api/auth")
public class Cadastro {

    private final UserService service;

    public Cadastro(UserService service) {
        this.service = service;
    }

    @PostMapping("/register")
    public ResponseEntity<String> register(@RequestBody RegisterRequest req) { 
        if (service.existeEmail(req.email())) { 
            return ResponseEntity.status(409).body("E-mail já cadastrado"); 
        }

        service.cadastrar(req.nome(), req.email(), req.celular(), req.senha()); 
        return ResponseEntity.ok("Conta criada"); 
    }

    public record RegisterRequest(String nome, String email, String celular, String senha) {}
}
