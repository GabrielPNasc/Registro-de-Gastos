package com.pires.RegistroDeGastos.Service;

import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder; // modifica: o service agora cria e devolve User
import org.springframework.stereotype.Service;

import com.pires.RegistroDeGastos.Model.User; // modifica: gera o hash da senha
import com.pires.RegistroDeGastos.Repository.UserRepository;

@Service
public class UserService {

    private final UserRepository repository;
    private final BCryptPasswordEncoder encoder = new BCryptPasswordEncoder(); 

    public UserService(UserRepository repository) {
        this.repository = repository;
    }

    public boolean existeEmail(String email) { 
        return repository.existsByEmail(email);
    }

    public User cadastrar(String nome, String email, String celular, String senha) { 
        User user = new User();
        user.setName(nome);
        user.setEmail(email);
        user.setNumber_cellphone(celular);
        user.setPassword(encoder.encode(senha)); 
        return repository.save(user); 
    }

    public boolean login(String email, String senha) { 
        return repository.findByEmail(email)
                .map(user -> encoder.matches(senha, user.getPassword())) 
                .orElse(false);
    }
}
