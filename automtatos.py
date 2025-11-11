class AutomatoFinitoDeterministico:
    def __init__(self):
        self.estados = {'q0', 'q1', 'q2'}
        self.estado_inicial = 'q0'
        self.estado_atual = self.estado_inicial
        self.estados_finais = {'q2'}
    
    def transicao(self, entrada):
        if self.estado_atual == 'q0':
            if entrada == '0':
                self.estado_atual = 'q1'
            else:
                self.estado_atual = 'q0'
        elif self.estado_atual == 'q1':
            if entrada == '0':
                self.estado_atual = 'q2'
            else:
                self.estado_atual = 'q0'
        elif self.estado_atual == 'q2':
            if entrada == '0':
                self.estado_atual = 'q2'
            else:
                self.estado_atual = 'q0'
    
    def checa_simbolos(self, palavra):
        for simbolo in palavra:
            self.transicao(simbolo)
        return self.estado_atual in self.estados_finais

def main():
    # Exemplo de uso:
    automato = AutomatoFinitoDeterministico()

    palavra1 = '1100'  # Vai aceitar, termina com "00"
    palavra2 = '101100'  # Vai aceitar, termina com "00"
    palavra3 = '0101'  # Não vai aceitar, não termina com "00"
    palavra4 = '00'  # Vai aceitar, termina com "00"
    palavra5 = '1'  # Não vai aceitar, não termina com "00"

    print(automato.checa_simbolos(palavra1))  # True
    print(automato.checa_simbolos(palavra2))  # True
    print(automato.checa_simbolos(palavra3))  # False
    print(automato.checa_simbolos(palavra4))  # True
    print(automato.checa_simbolos(palavra5))  # False

if __name__ == "__main__":
    main()